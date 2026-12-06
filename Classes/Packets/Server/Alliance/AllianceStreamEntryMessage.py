from Classes.Packets.PiranhaMessage import PiranhaMessage
from Classes.Instances.Classes.Alliance import encodeStreamEntry


class AllianceStreamEntryMessage(PiranhaMessage):
    """Silence AllianceStreamEntryMessage. fields: Entry."""

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields, player=None):
        encodeStreamEntry(self, fields["Entry"])

    def decode(self):
        return {}

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 24312

    def getMessageVersion(self):
        return self.messageVersion
