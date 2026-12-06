from Classes.Packets.PiranhaMessage import PiranhaMessage


class AllianceResponseMessage(PiranhaMessage):
    """Silence AllianceResponseMessage. fields: ResponseType, RemainingSeconds.

    Response types used by Silence: 10 settings changed, 20 created, 40 joined,
    70 member kicked, 80 left, 100 you were kicked."""

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields, player=None):
        self.writeVInt(fields["ResponseType"])
        self.writeVInt(fields.get("RemainingSeconds", 0))

    def decode(self):
        return {}

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 24333

    def getMessageVersion(self):
        return self.messageVersion
