"""
Port of Silence's club storage + club-wide behaviour:
  HashCore.Laser.Server/Database/Alliances.cs        (Create/Save/Load/Search/GetRandomAlliances/GetRankingList)
  HashCore.Laser.Server/Database/Cache/AllianceCache.cs (in-memory cache)
  HashCore.Laser.Logic/Club/Alliance.cs              (AddStreamEntry, SendChatMessage, SendAllianceStreamEntryToAll, ...)
  HashCore.Laser.Server/Networking/Message/MessageManager.cs  SendMyAllianceData
  HashCore.Laser.Server/Networking/Session/Sessions.cs        AllianceOnlineStatusUpdated on login/logout

Storage is a JSON file (Database/alliances.json) instead of MySQL.
"""
import json
import random
import threading
import time

from Classes.ClientsManager import ClientsManager
from Classes.Database.DatabaseHandler import DatabaseHandler
from Classes.Instances.Classes import Alliance as AllianceModel
from Classes.Instances.Classes.Alliance import (
    MAX_STREAM_ENTRY_COUNT, AllianceRole, newStreamEntry, StreamEntryType, isSendable, isStorable,
)


def _key(allianceID):
    return f"{allianceID[0]}-{allianceID[1]}"


class AllianceManager:
    lock = threading.RLock()
    _cache = None
    _idCounter = 0

    # ---- storage (Alliances.cs / AllianceCache.cs) -----------------------------
    @staticmethod
    def _ensureLoaded():
        if AllianceManager._cache is not None:
            return
        with AllianceManager.lock:
            if AllianceManager._cache is not None:
                return
            cache = {}
            maxID = 0
            for alliance in DatabaseHandler.alliances.values():
                cache[_key(alliance["ID"])] = alliance
                maxID = max(maxID, alliance["ID"][1])
            AllianceManager._idCounter = maxID
            AllianceManager._cache = cache

    @staticmethod
    def create(alliance):
        AllianceManager._ensureLoaded()
        with AllianceManager.lock:
            AllianceManager._idCounter += 1
            alliance["ID"] = [0, AllianceManager._idCounter]
            AllianceManager._cache[_key(alliance["ID"])] = alliance
            AllianceManager.save(alliance)
            return alliance

    @staticmethod
    def save(alliance):
        with AllianceManager.lock:
            DatabaseHandler.alliances.set(_key(alliance["ID"]), alliance)

    @staticmethod
    def delete(alliance):
        AllianceManager._ensureLoaded()
        with AllianceManager.lock:
            AllianceManager._cache.pop(_key(alliance["ID"]), None)
            DatabaseHandler.alliances.delete(_key(alliance["ID"]))

    @staticmethod
    def load(allianceID):
        """Returns the live (cached) alliance dict. Mutate it only under AllianceManager.lock."""
        if not allianceID or (allianceID[0] == 0 and allianceID[1] == 0):
            return None
        AllianceManager._ensureLoaded()
        return AllianceManager._cache.get(_key(allianceID))

    @staticmethod
    def snapshot(alliance):
        """Deep copy for encoding outside the lock."""
        with AllianceManager.lock:
            return json.loads(json.dumps(alliance))

    @staticmethod
    def all():
        AllianceManager._ensureLoaded()
        with AllianceManager.lock:
            return list(AllianceManager._cache.values())

    @staticmethod
    def getRandomAlliances(maxCount):
        alliances = AllianceManager.all()
        random.shuffle(alliances)
        limit = max(1, min(maxCount, 50))
        return [AllianceManager.snapshot(a) for a in alliances[:limit]]

    @staticmethod
    def search(term, limit):
        term = (term or "").strip().lower()
        result = []
        for alliance in AllianceManager.all():
            if term == "" or term in alliance["Name"].lower() or term == _key(alliance["ID"]):
                result.append(AllianceManager.snapshot(alliance))
            if len(result) >= limit:
                break
        return result

    @staticmethod
    def getRankingList():
        alliances = sorted(AllianceManager.all(), key=AllianceManager.getTrophies, reverse=True)
        return [AllianceManager.snapshot(a) for a in alliances[:200]]

    # ---- alliance helpers (Alliance.cs) --------------------------------------------
    @staticmethod
    def getLivePlayer(playerID):
        connection = ClientsManager.GetConnection(playerID)
        return connection.player if connection is not None else None

    @staticmethod
    def getTrophies(alliance):
        total = 0
        for member in alliance["Members"]:
            live = AllianceManager.getLivePlayer(member["ID"])
            trophies = live.Trophies if live is not None else member.get("Trophies", 0)
            total += max(0, min(int(trophies), AllianceModel.MAX_MEMBER_TROPHIES))
        return total

    @staticmethod
    def getOnlineCount(alliance):
        return sum(1 for m in list(alliance["Members"]) if ClientsManager.IsOnline(m["ID"]))

    @staticmethod
    def getMember(alliance, playerID):
        for member in alliance["Members"]:
            if member["ID"] == list(playerID):
                return member
        return None

    @staticmethod
    def removeMember(alliance, playerID):
        alliance["Members"] = [m for m in alliance["Members"] if m["ID"] != list(playerID)]

    @staticmethod
    def addStreamEntry(alliance, entry):
        """Alliance.AddStreamEntry -> AllianceStream.AddEntry + SendAllianceStreamEntryToAll."""
        if not isSendable(entry):
            return  # never send a line the v48 client may not be able to read
        with AllianceManager.lock:
            if isStorable(entry):
                entries = alliance["Stream"]["Entries"]
                if len(entries) >= MAX_STREAM_ENTRY_COUNT:
                    entries.pop(0)
                entries.append(entry)
            AllianceManager.save(alliance)
            members = [list(m["ID"]) for m in alliance["Members"]]
            entryCopy = json.loads(json.dumps(entry))
        for memberID in members:
            ClientsManager.SendToPlayer(memberID, 24312, {"Entry": entryCopy})

    @staticmethod
    def sendChatMessage(alliance, playerID, message):
        """Alliance.SendChatMessage -> AllianceStream.SendChatMessage."""
        with AllianceManager.lock:
            member = AllianceManager.getMember(alliance, playerID)
            if member is None:
                return
            entry = newStreamEntry(alliance, StreamEntryType.CHAT, member)
            entry["Message"] = message
        AllianceManager.addStreamEntry(alliance, entry)

    @staticmethod
    def addEventEntry(alliance, author, event, targetID, targetName):
        with AllianceManager.lock:
            entry = newStreamEntry(alliance, StreamEntryType.EVENT, author)
            entry["Event"] = event
            entry["EventValue"] = 0
            entry["PlayerID"] = list(targetID)
            entry["PlayerName"] = targetName
        AllianceManager.addStreamEntry(alliance, entry)

    # ---- player <-> alliance link (ClientAvatar.AllianceId/AllianceRole) -------------
    @staticmethod
    def setPlayerAlliance(playerID, allianceID, role):
        live = AllianceManager.getLivePlayer(playerID)
        if live is not None:
            live.AllianceID = list(allianceID)
            live.AllianceRole = role
            live.save()
            return
        data = DatabaseHandler.loadPlayer(playerID)
        if data is not None:
            data["AllianceID"] = list(allianceID)
            data["AllianceRole"] = role
            DatabaseHandler.savePlayer(playerID, data)

    @staticmethod
    def getPlayerRecord(playerID):
        """(name, allianceID, role) for any player, online or offline."""
        live = AllianceManager.getLivePlayer(playerID)
        if live is not None:
            return live.Name, list(live.AllianceID), live.AllianceRole
        data = DatabaseHandler.loadPlayer(playerID)
        if data is None:
            return None
        return data.get("Name", "Brawler"), data.get("AllianceID", [0, 0]), data.get("AllianceRole", 0)

    @staticmethod
    def chooseNewLeader(alliance):
        """Not in Silence (a club could end up with no President): promote the
        highest-ranked remaining member when the President leaves or is removed."""
        if not alliance["Members"]:
            return None
        best = max(alliance["Members"], key=lambda m: AllianceRole.rank(m["Role"]))
        best["Role"] = AllianceRole.LEADER
        AllianceManager.setPlayerAlliance(best["ID"], alliance["ID"], AllianceRole.LEADER)
        return best

    # ---- messages to clients -------------------------------------------------------
    @staticmethod
    def sendMyAllianceData(connection, alliance):
        """MessageManager.SendMyAllianceData: MyAllianceMessage + AllianceStreamMessage."""
        from Classes.Messaging import Messaging
        snap = AllianceManager.snapshot(alliance)
        fields = {"Socket": connection.client, "Alliance": snap,
                  "OnlineMembers": AllianceManager.getOnlineCount(snap)}
        Messaging.sendMessage(24399, fields, connection.cryptoInit, connection.player)
        # Lines already saved by the first version (join/leave/kick events) are
        # filtered here, so accounts that were crashing can log in again.
        entries = [e for e in snap["Stream"]["Entries"] if isStorable(e)]
        if AllianceModel.STREAM_HISTORY_AS_SINGLE_ENTRIES:
            Messaging.sendMessage(24311, {"Socket": connection.client, "Entries": []},
                                  connection.cryptoInit, connection.player)
            for entry in entries[-AllianceModel.STREAM_HISTORY_REPLAY_COUNT:]:
                Messaging.sendMessage(24312, {"Socket": connection.client, "Entry": entry},
                                      connection.cryptoInit, connection.player)
        else:
            Messaging.sendMessage(24311, {"Socket": connection.client, "Entries": entries},
                                  connection.cryptoInit, connection.player)

    @staticmethod
    def sendResponse(connection, responseType):
        from Classes.Messaging import Messaging
        Messaging.sendMessage(24333, {"Socket": connection.client, "ResponseType": responseType},
                              connection.cryptoInit, connection.player)

    @staticmethod
    def broadcastOnlineStatus(player, status):
        """Sessions.cs / MessageManager: AllianceOnlineStatusUpdatedMessage to every online member."""
        alliance = AllianceManager.load(player.AllianceID) if player.isInAlliance() else None
        if alliance is None:
            return
        with AllianceManager.lock:
            members = [list(m["ID"]) for m in alliance["Members"]]
            member = AllianceManager.getMember(alliance, player.ID)
            if member is not None:
                member["LastOnline"] = int(time.time())
        fields = {
            "Members": len(members),
            "OnlineMembers": AllianceManager.getOnlineCount(alliance),
            "AvatarID": list(player.ID),
            # same rule as member lists: no unconfirmed online value unless switched on
            "PlayerStatus": status if AllianceModel.MEMBER_ONLINE_MODE != "offline" else 0,
        }
        for memberID in members:
            if memberID != list(player.ID):
                ClientsManager.SendToPlayer(memberID, 20207, fields)
