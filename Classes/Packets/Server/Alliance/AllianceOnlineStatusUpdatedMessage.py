from Classes.Packets.PiranhaMessage import PiranhaMessage


class AllianceOnlineStatusUpdatedMessage(PiranhaMessage):
    """Silence AllianceOnlineStatusUpdatedMessage. fields: Members, OnlineMembers, AvatarID, PlayerStatus."""

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields, player=None):
        self.writeVInt(fields["Members"])
        self.writeVInt(fields["OnlineMembers"])
        self.writeVInt(1)
        self.writeLong(fields["AvatarID"][0], fields["AvatarID"][1])
        self.writeVInt(fields["PlayerStatus"])
        self.writeVInt(0)
        self.writeBoolean(False)
        self.writeVInt(0)
        self.writeVInt(0)

    def decode(self):
        return {}

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 20207

    def getMessageVersion(self):
        return self.messageVersion
