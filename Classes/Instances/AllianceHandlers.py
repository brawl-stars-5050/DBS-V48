"""
Port of the club handlers in Silence's
HashCore.Laser.Server/Networking/Message/MessageManager.cs:

  CreateAllianceReceived            14301
  AskForAllianceDataReceived        14302
  AskForJoinableAllianceListReceived 14303
  JoinAllianceReceived              14305
  KickAllianceMemberReceived        14307
  LeaveAllianceReceived             14308
  ChatToAllianceStreamReceived      14315
  ChangeAllianceSettingsReceived    14316
  SearchAlliancesReceived           14324
  PremadeChatToAlliance             14469 (and 14369 when not in a team)

`connection` is DBS's Connection (has .client, .player, .cryptoInit).
"""
from Classes.ClientsManager import ClientsManager
from Classes.Instances.AllianceManager import AllianceManager
from Classes.Instances.Classes.Alliance import (
    MAX_MEMBERS, AllianceEvent, AllianceRole, StreamEntryType,
    newAlliance, newMember, newStreamEntry,
)
from Classes.Messaging import Messaging


def _send(connection, messageType, fields):
    payload = dict(fields)
    payload["Socket"] = connection.client
    Messaging.sendMessage(messageType, payload, connection.cryptoInit, connection.player)


def _validBadge(badge):
    # Silence checks against alliance_badges.csv; DBS ships no csv, so accept any sane low id.
    if badge and badge[0] == 8 and 0 <= badge[1] < 1000:
        return badge[1]
    return 0


def _regionCode(regionRef, fallback):
    if regionRef and regionRef[0] != 0:
        try:
            from Classes.Files.Classes.Regions import Regions
            code = Regions().getRegionByID(regionRef[1])
            if code:
                return code
        except Exception:
            pass  # regions.csv is not shipped with DBS-V48
    return fallback or "CA"


def _clampType(allianceType):
    return allianceType if 1 <= allianceType <= 3 else 1


# ---- 14301 ------------------------------------------------------------------------
def createAlliance(connection, fields):
    player = connection.player
    if player.isInAlliance():
        return

    alliance = newAlliance()
    alliance["Name"] = (fields.get("Name") or "").strip()[:30] or "Alliance"
    alliance["Description"] = (fields.get("Description") or "")[:250]
    alliance["RequiredTrophies"] = max(0, fields.get("RequiredTrophies", 0))
    alliance["Type"] = _clampType(fields.get("Type", 1))
    alliance["FamilyFriendly"] = bool(fields.get("FamilyFriendly", False))
    regionRef = fields.get("RegionRef") or [0, 0]
    alliance["RegionRef"] = list(regionRef)
    alliance["Region"] = _regionCode(regionRef, player.Region)
    alliance["Badge"] = _validBadge(fields.get("BadgeRef"))

    alliance["Members"].append(newMember(player, AllianceRole.LEADER))
    AllianceManager.create(alliance)

    player.AllianceRole = AllianceRole.LEADER
    player.AllianceID = list(alliance["ID"])
    player.save()

    AllianceManager.sendResponse(connection, 20)
    AllianceManager.sendMyAllianceData(connection, alliance)


# ---- 14302 ------------------------------------------------------------------------
def askForAllianceData(connection, fields):
    alliance = AllianceManager.load(fields.get("AllianceID"))
    if alliance is None:
        return
    _send(connection, 24301, {
        "Alliance": AllianceManager.snapshot(alliance),
        "IsMyAlliance": list(fields["AllianceID"]) == list(connection.player.AllianceID),
    })


# ---- 14303 ------------------------------------------------------------------------
def askForJoinableAllianceList(connection, fields):
    _send(connection, 24304, {"Alliances": AllianceManager.getRandomAlliances(10)})


# ---- 14305 ------------------------------------------------------------------------
def joinAlliance(connection, fields):
    player = connection.player
    alliance = AllianceManager.load(fields.get("AllianceID"))
    if player.isInAlliance():
        return
    if alliance is None:
        return

    with AllianceManager.lock:
        if len(alliance["Members"]) >= MAX_MEMBERS:
            return
        if AllianceManager.getMember(alliance, player.ID) is not None:
            return
        joiner = newMember(player, AllianceRole.MEMBER)

    # Silence posts the "joined" event before adding the member
    AllianceManager.addEventEntry(alliance, joiner, AllianceEvent.JOINED, player.ID, player.Name)

    with AllianceManager.lock:
        alliance["Members"].append(joiner)
        AllianceManager.save(alliance)

    player.AllianceRole = AllianceRole.MEMBER
    player.AllianceID = list(alliance["ID"])
    player.save()

    AllianceManager.sendResponse(connection, 40)
    AllianceManager.sendMyAllianceData(connection, alliance)
    AllianceManager.broadcastOnlineStatus(player, 2)


# ---- 14307 ------------------------------------------------------------------------
def kickAllianceMember(connection, fields):
    player = connection.player
    if not player.isInAlliance():
        return
    alliance = AllianceManager.load(player.AllianceID)
    if alliance is None:
        return

    targetID = list(fields.get("AccountID") or [0, 0])
    with AllianceManager.lock:
        target = AllianceManager.getMember(alliance, targetID)
        kicker = AllianceManager.getMember(alliance, player.ID)
        if target is None or kicker is None or targetID == list(player.ID):
            return
        # Silence: `if (kicker.Role <= target.Role) return;` -- compared by rank here
        if AllianceRole.rank(kicker["Role"]) <= AllianceRole.rank(target["Role"]):
            return
        if AllianceRole.rank(kicker["Role"]) < AllianceRole.rank(AllianceRole.ELDER):
            return
        AllianceManager.removeMember(alliance, targetID)
        AllianceManager.save(alliance)
        targetName = target["Name"]

    AllianceManager.setPlayerAlliance(targetID, [0, 0], AllianceRole.NONE)
    AllianceManager.addEventEntry(alliance, kicker, AllianceEvent.KICKED, targetID, targetName)

    AllianceManager.sendResponse(connection, 70)

    if ClientsManager.IsOnline(targetID):
        ClientsManager.SendToPlayer(targetID, 24333, {"ResponseType": 100})
        ClientsManager.SendToPlayer(targetID, 24399, {"Alliance": None})


# ---- 14308 ------------------------------------------------------------------------
def leaveAlliance(connection, fields):
    player = connection.player
    if not player.isInAlliance():
        return
    alliance = AllianceManager.load(player.AllianceID)
    if alliance is None:
        # club vanished: just clear the stale link
        player.AllianceID = [0, 0]
        player.AllianceRole = AllianceRole.NONE
        player.save()
        _send(connection, 24399, {"Alliance": None})
        return

    with AllianceManager.lock:
        leaver = AllianceManager.getMember(alliance, player.ID) or newMember(player, player.AllianceRole)
        wasLeader = leaver["Role"] == AllianceRole.LEADER
        AllianceManager.removeMember(alliance, player.ID)
        empty = len(alliance["Members"]) == 0

    player.AllianceID = [0, 0]
    player.AllianceRole = AllianceRole.NONE
    player.save()

    if empty:
        # Not in Silence: drop empty clubs so they stop showing up in search/joinable lists
        AllianceManager.delete(alliance)
    else:
        if wasLeader:
            AllianceManager.chooseNewLeader(alliance)
        leaver = dict(leaver, Role=AllianceRole.NONE)  # Silence writes the role after reset
        AllianceManager.addEventEntry(alliance, leaver, AllianceEvent.LEFT, player.ID, player.Name)
        AllianceManager.save(alliance)

    AllianceManager.sendResponse(connection, 80)
    _send(connection, 24399, {"Alliance": None})


# ---- 14315 ------------------------------------------------------------------------
def chatToAllianceStream(connection, fields):
    player = connection.player
    alliance = AllianceManager.load(player.AllianceID)
    if alliance is None:
        return
    message = fields.get("Message") or ""
    if not message.strip():
        return
    AllianceManager.sendChatMessage(alliance, player.ID, message[:250])


# ---- 14316 ------------------------------------------------------------------------
def changeAllianceSettings(connection, fields):
    player = connection.player
    if not player.isInAlliance():
        return
    if player.AllianceRole != AllianceRole.LEADER:
        return
    alliance = AllianceManager.load(player.AllianceID)
    if alliance is None:
        return

    with AllianceManager.lock:
        alliance["Badge"] = _validBadge(fields.get("BadgeRef"))
        alliance["Description"] = (fields.get("Description") or "")[:250]
        alliance["RequiredTrophies"] = max(0, fields.get("RequiredTrophies", 0))
        alliance["Type"] = _clampType(fields.get("Type", 1))
        alliance["FamilyFriendly"] = bool(fields.get("FamilyFriendly", False))
        regionRef = fields.get("RegionRef") or [0, 0]
        alliance["RegionRef"] = list(regionRef)
        alliance["Region"] = _regionCode(regionRef, alliance.get("Region"))
        AllianceManager.save(alliance)

    AllianceManager.sendResponse(connection, 10)
    snap = AllianceManager.snapshot(alliance)
    _send(connection, 24399, {"Alliance": snap, "OnlineMembers": AllianceManager.getOnlineCount(snap)})


# ---- 14324 ------------------------------------------------------------------------
def searchAlliances(connection, fields):
    maxResults = fields.get("MaxResults", 0)
    limit = 30 if maxResults <= 0 else min(maxResults, 50)
    result = []
    for alliance in AllianceManager.search(fields.get("SearchTerm", ""), limit):
        if fields.get("FamilyFriendlyOnly") and not alliance["FamilyFriendly"]:
            continue
        result.append(alliance)
    _send(connection, 24310, {"SearchTerm": fields.get("SearchTerm", ""), "Alliances": result})


# ---- 14469 / 14369 ----------------------------------------------------------------
def premadeChatToAlliance(connection, fields):
    player = connection.player
    if not player.isInAlliance():
        return
    alliance = AllianceManager.load(player.AllianceID)
    if alliance is None:
        return

    with AllianceManager.lock:
        author = AllianceManager.getMember(alliance, player.ID)
        if author is None:
            return
        entry = newStreamEntry(alliance, StreamEntryType.QUICK_CHAT, author)
        entry["MessageDataRef"] = list(fields.get("MessageDataRef") or [0, 0])
        targetID = list(fields.get("TargetID") or [0, 0])
        entry["TargetID"] = targetID
        entry["Unknown1"] = fields.get("Unknown1", 0)
        entry["Unknown2"] = fields.get("Unknown2", 0)
        target = AllianceManager.getMember(alliance, targetID) if targetID != [0, 0] else None
        entry["TargetPlayerName"] = target["Name"] if target else ""

    AllianceManager.addStreamEntry(alliance, entry)


# ---- login / profile helpers -------------------------------------------------------
def onLogin(connection):
    """Silence login flow: MyAllianceMessage (+ stream) and online status to the club."""
    player = connection.player
    alliance = AllianceManager.load(player.AllianceID) if player.isInAlliance() else None
    if alliance is None or AllianceManager.getMember(alliance, player.ID) is None:
        if player.isInAlliance():
            # stale link (club deleted or we were kicked while offline)
            player.AllianceID = [0, 0]
            player.AllianceRole = AllianceRole.NONE
            player.save()
        _send(connection, 24399, {"Alliance": None})
        return
    with AllianceManager.lock:
        member = AllianceManager.getMember(alliance, player.ID)
        player.AllianceRole = member["Role"]
    AllianceManager.sendMyAllianceData(connection, alliance)
    AllianceManager.broadcastOnlineStatus(player, 2)


def onNameChanged(player):
    alliance = AllianceManager.load(player.AllianceID) if player.isInAlliance() else None
    if alliance is None:
        return
    with AllianceManager.lock:
        member = AllianceManager.getMember(alliance, player.ID)
        if member is not None:
            member["Name"] = player.Name
            AllianceManager.save(alliance)
