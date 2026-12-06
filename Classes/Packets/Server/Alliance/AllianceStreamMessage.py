from Classes.Packets.PiranhaMessage import PiranhaMessage
from Classes.Instances.Classes.Alliance import encodeStreamEntry


class AllianceStreamMessage(PiranhaMessage):
    """Silence AllianceStreamMessage. fields: Entries (list or None)."""

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields, player=None):
        entries = fields.get("Entries")
        if entries is None:
            self.writeVInt(-1)
            return
        self.writeVInt(len(entries))
        for entry in entries:
            encodeStreamEntry(self, entry)

    def decode(self):
        return {}

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 24311

    def getMessageVersion(self):
        return self.messageVersion
