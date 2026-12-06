"""
Club (alliance) model, ported from Silence:
  HashCore.Laser.Logic/Club/Alliance.cs, AllianceHeader.cs, AllianceMember.cs,
  AllianceStream.cs, AllianceStreamEntry.cs

Silence targets a much newer client, so the *logic* is ported as-is but every
encoder below writes the v48 layout. The header/member layouts come from the
v48 packet captures that already existed in DBS-V48 (AllianceDataMessage /
MyAllianceMessage / PlayerProfileMessage). Stream entries follow the layout
shared by Silence and its older ancestors; the few spots where newer clients
added fields are behind the switches just below, so they can be flipped
without touching the encoders if the v48 client disagrees.
"""
import time

# ---- v48 wire-format switches -------------------------------------------------
# Silence (v6x) writes an extra Boolean after a chat message. Off for v48.
CHAT_ENTRY_TRAILING_BOOL = False
# Silence (v6x) writes an extra VInt "event value" in join/leave/kick entries. Off for v48.
EVENT_ENTRY_HAS_VALUE = False

# Crash safety for the v48 client.
# A joiner (unlike the creator) receives a club history that already holds the
# "joined" event, and gets that history again on every login, so a layout the
# client cannot read crashes it on every login. Join/leave/kick events and pins
# use the least certain layouts (they come from Silence's v6x client), so they
# are off by default. Chat messages stay on.
SEND_EVENT_ENTRIES = False
# Pins/emotes are sent live to everyone online, but by default they are not kept
# in the history, so they are never part of the login packets.
SEND_QUICK_CHAT_ENTRIES = True
STORE_QUICK_CHAT_IN_HISTORY = True   # emote format confirmed working on v48

# Values the v48 client looks up in its own tables. The DBS player defaults
# (level 500, 999999 trophies) are outside what the v48 capture showed, which
# crashed the club details screen. Keep member values inside these limits.
MAX_MEMBER_LEVEL = 200
MAX_MEMBER_TROPHIES = 50000

# Every real v48 club header in the DBS captures has 0 in the region-reference
# slot (only the region text is filled). Writing the reference the client sent
# at creation can crash the club details screen, so it is off.
WRITE_REGION_REFERENCE = False

# How online members are written in member lists. Only the offline form
# (status 0 + seconds since last seen) is confirmed on v48, so every member is
# written that way. "status" (2, 0) and "silence" (2, -1) are untested on v48.
MEMBER_ONLINE_MODE = "offline"


def memberStatusValues(online, lastOnline):
    seconds = max(0, int(time.time()) - (lastOnline or 0)) if lastOnline else 0
    if online and MEMBER_ONLINE_MODE == "status":
        return 2, 0
    if online and MEMBER_ONLINE_MODE == "silence":
        return 2, -1
    return 0, 0 if online else seconds
# Send the history as one AllianceStreamEntryMessage per line instead of one big
# AllianceStreamMessage, so a field that differs in v48 cannot shift every
# following line out of place.
STREAM_HISTORY_AS_SINGLE_ENTRIES = True
STREAM_HISTORY_REPLAY_COUNT = 50

MAX_STREAM_ENTRY_COUNT = 200   # AllianceStream.MAX_STREAM_ENTRY_COUNT
MAX_MEMBERS_ENCODED = 100      # Alliance.Encode: Members.Take(100)
MAX_MEMBERS = 100


class AllianceRole:
    NONE = 0
    MEMBER = 1
    LEADER = 2      # President
    ELDER = 3       # Senior
    CO_LEADER = 4   # Vice-President

    # The csv ids are not in rank order (2 is the top). Silence compared the raw
    # numbers, which let a Senior (3) kick the President (2); compare by rank instead.
    _RANK = {NONE: 0, MEMBER: 1, ELDER: 2, CO_LEADER: 3, LEADER: 4}

    @staticmethod
    def rank(role):
        return AllianceRole._RANK.get(role, 0)


class StreamEntryType:
    CHAT = 2          # AllianceStreamEntry.TYPE_CHAT
    JOIN_REQUEST = 3  # TYPE_JOIN_REQUEST
    EVENT = 4         # TYPE_EVENT
    QUICK_CHAT = 8    # TYPE_QUICK_CHAT (pins)


class AllianceEvent:
    KICKED = 1
    JOINED = 3
    LEFT = 4


def newAlliance():
    """Defaults from Silence's Alliance() constructor."""
    return {
        "ID": [0, 0],
        "Name": "Alliance",
        "Description": "",
        "Badge": 0,               # low id of DataReference(8, x)
        "Type": 1,                # 1 open, 2 invite only, 3 closed
        "RequiredTrophies": 0,
        "RegionRef": [0, 0],      # DataReference (high 0 = none)
        "Region": "CA",
        "FamilyFriendly": False,
        "Members": [],
        "Stream": {"EntryIdCounter": 0, "Entries": []},
    }


def newMember(player, role):
    """AllianceMember(ClientAvatar) constructor."""
    return {
        "ID": list(player.ID),
        "Name": player.Name,
        "Thumbnail": player.Thumbnail,
        "Namecolor": player.Namecolor,
        "Trophies": player.Trophies,
        "Level": player.Level,
        "Role": role,
        "LastOnline": int(time.time()),
    }


def newStreamEntry(alliance, entryType, author):
    """Common header fields of AllianceStreamEntry. `author` is a member dict."""
    stream = alliance["Stream"]
    stream["EntryIdCounter"] += 1
    return {
        "Type": entryType,
        "ID": stream["EntryIdCounter"],
        "AuthorID": list(author["ID"]),
        "AuthorName": author["Name"],
        "AuthorRole": author["Role"],
        "SendTime": int(time.time()),
    }


def isSendable(entry):
    """May this line be sent live to online members?"""
    t = entry.get("Type")
    if t == StreamEntryType.CHAT:
        return True
    if t == StreamEntryType.EVENT:
        return SEND_EVENT_ENTRIES
    if t == StreamEntryType.QUICK_CHAT:
        return SEND_QUICK_CHAT_ENTRIES
    return False


def isStorable(entry):
    """May this line be kept in the history that is sent again on every login?"""
    if not isSendable(entry):
        return False
    if entry.get("Type") == StreamEntryType.QUICK_CHAT:
        return STORE_QUICK_CHAT_IN_HISTORY
    return True


def _clamp(value, low, high):
    try:
        return max(low, min(int(value), high))
    except (TypeError, ValueError):
        return low


# ---- encoders (v48) ------------------------------------------------------------

def _writeRef(stream, ref, defaultHigh=0):
    if ref and ref[0] != 0:
        stream.writeDataReference(ref[0], ref[1])
    else:
        stream.writeVInt(0)


def encodeHeader(stream, alliance, onlineMembers):
    """AllianceHeader.Encode, v48 layout (matches the DBS captures)."""
    from Classes.Instances.AllianceManager import AllianceManager
    stream.writeLong(alliance["ID"][0], alliance["ID"][1])
    stream.writeString(alliance["Name"])
    stream.writeDataReference(8, alliance["Badge"])
    stream.writeVInt(alliance["Type"])
    stream.writeVInt(len(alliance["Members"]))
    stream.writeVInt(AllianceManager.getTrophies(alliance))
    stream.writeVInt(alliance["RequiredTrophies"])
    if WRITE_REGION_REFERENCE:
        _writeRef(stream, alliance.get("RegionRef"))
    else:
        stream.writeVInt(0)
    stream.writeString(alliance.get("Region") or "CA")
    stream.writeVInt(onlineMembers)
    stream.writeBoolean(alliance["FamilyFriendly"])
    stream.writeVInt(0)


def encodeMember(stream, member):
    """AllianceMember.Encode, v48 layout (matches the DBS capture)."""
    from Classes.Instances.AllianceManager import AllianceManager
    live = AllianceManager.getLivePlayer(member["ID"])
    online = live is not None
    if live is not None:
        member["Name"] = live.Name
        member["Thumbnail"] = live.Thumbnail
        member["Namecolor"] = live.Namecolor
        member["Trophies"] = live.Trophies
        member["Level"] = live.Level

    stream.writeLong(member["ID"][0], member["ID"][1])
    stream.writeVInt(member["Role"])
    stream.writeVInt(_clamp(member.get("Trophies", 0), 0, MAX_MEMBER_TROPHIES))
    status, lastSeen = memberStatusValues(online, member.get("LastOnline", 0))
    stream.writeVInt(status)
    stream.writeVInt(lastSeen)
    stream.writeVInt(0)                             # highest power league rank (0 = none)
    stream.writeBoolean(False)

    # PlayerDisplayData
    stream.writeString(member["Name"])
    stream.writeVInt(100)
    stream.writeVInt(28000000 + member.get("Thumbnail", 0))
    stream.writeVInt(43000000 + member.get("Namecolor", 0))
    stream.writeVInt(0)

    stream.writeVInt(-1)
    stream.writeBoolean(False)                      # no club league block
    stream.writeVInt(_clamp(member.get("Level", 1), 1, MAX_MEMBER_LEVEL))  # experience level


def encodeAlliance(stream, alliance, onlineMembers):
    """Alliance.Encode."""
    encodeHeader(stream, alliance, onlineMembers)
    stream.writeString(alliance["Description"])
    members = alliance["Members"][:MAX_MEMBERS_ENCODED]
    stream.writeVInt(len(members))
    for member in members:
        encodeMember(stream, member)


def encodeStreamEntry(stream, entry):
    """AllianceStreamEntry.Encode."""
    stream.writeVInt(entry["Type"])

    # EncodeHeader
    stream.writeVLong(0, entry["ID"])
    stream.writeVLong(entry["AuthorID"][0], entry["AuthorID"][1])
    stream.writeString(entry["AuthorName"])
    stream.writeVInt(entry["AuthorRole"])
    stream.writeVInt(min(max(0, int(time.time()) - entry.get("SendTime", int(time.time()))), 2592000))
    stream.writeBoolean(False)

    entryType = entry["Type"]
    if entryType == StreamEntryType.EVENT:
        stream.writeVInt(entry["Event"])
        if EVENT_ENTRY_HAS_VALUE:
            stream.writeVInt(entry.get("EventValue", 0))
        playerID = entry.get("PlayerID")
        hasPlayer = bool(playerID) and (playerID[0] != 0 or playerID[1] != 0)
        stream.writeBoolean(hasPlayer)
        if hasPlayer:
            stream.writeVLong(playerID[0], playerID[1])
            stream.writeString(entry.get("PlayerName", ""))

    elif entryType == StreamEntryType.JOIN_REQUEST:
        stream.writeString(entry.get("Message", ""))
        stream.writeString(entry.get("PlayerName", ""))
        stream.writeVInt(entry.get("RequestState", 0))
        stream.writeString(entry.get("PlayerName", ""))
        stream.writeVInt(100)
        stream.writeVInt(28000000)
        stream.writeVInt(43000000)
        stream.writeVInt(0)

    elif entryType == StreamEntryType.QUICK_CHAT:
        msg = entry.get("MessageDataRef") or [0, 0]
        _writeRef(stream, msg)
        targetID = entry.get("TargetID") or [0, 0]
        hasTarget = targetID[0] != 0 or targetID[1] != 0
        stream.writeBoolean(hasTarget)
        if hasTarget:
            stream.writeLong(targetID[0], targetID[1])
        stream.writeString(entry.get("TargetPlayerName", ""))
        stream.writeVInt(entry.get("Unknown1", 0))
        stream.writeVInt(entry.get("Unknown2", 0))

    else:  # chat
        stream.writeString(entry.get("Message", ""))
        if CHAT_ENTRY_TRAILING_BOOL:
            stream.writeBoolean(False)


class Alliance:
    """Kept for compatibility with the old stub import path."""
    new = staticmethod(newAlliance)
