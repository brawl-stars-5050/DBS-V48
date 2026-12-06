from Classes.Packets.PiranhaMessage import PiranhaMessage


class AllianceClientMessage(PiranhaMessage):
    """Shared base for the club requests ported from Silence.

    Newer clients (Silence) append extra fields to some of these requests. Those
    trailing reads go through `tail()`, so a shorter v48 payload just falls back
    to the default instead of raising."""

    handler = None

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def tail(self, reader, default=None):
        try:
            if self.offset >= len(self.messagePayload):
                return default
            return reader()
        except Exception:
            return default

    def encode(self, fields):
        pass

    def execute(message, calling_instance, fields, cryptoInit):
        if message.handler is not None:
            type(message).handler(calling_instance, fields)

    def getMessageVersion(self):
        return self.messageVersion
