from Classes.Packets.PiranhaMessage import PiranhaMessage
from Classes.Instances.Classes.Alliance import encodeHeader


class MyAllianceMessage(PiranhaMessage):
    """Silence MyAllianceMessage. fields: Alliance (snapshot or None), OnlineMembers."""

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields, player=None):
        alliance = fields.get("Alliance")
        self.writeVInt(fields.get("OnlineMembers", 0) if alliance else 0)
        if alliance is not None:
            self.writeBoolean(True)
            self.writeDataReference(25, player.AllianceRole if player is not None and player.AllianceRole else 1)
            encodeHeader(self, alliance, fields.get("OnlineMembers", 0))
        else:
            self.writeBoolean(False)
        self.writeBoolean(False)

    def decode(self):
        return {}

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 24399

    def getMessageVersion(self):
        return self.messageVersion
