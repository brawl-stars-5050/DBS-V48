from Classes.Packets.PiranhaMessage import PiranhaMessage
from Classes.Instances.Classes.Alliance import encodeMember


class AllianceMemberMessage(PiranhaMessage):
    """Silence AllianceMemberMessage. fields: AllianceID, Member."""

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields, player=None):
        self.writeLong(fields["AllianceID"][0], fields["AllianceID"][1])
        encodeMember(self, fields["Member"])

    def decode(self):
        return {}

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 24308

    def getMessageVersion(self):
        return self.messageVersion
