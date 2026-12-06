from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class ChatToAllianceStreamMessage(AllianceClientMessage):
    """Silence ChatToAllianceStreamMessage (14315)."""

    handler = AllianceHandlers.chatToAllianceStream

    def decode(self):
        fields = {}
        fields["Message"] = self.readString()
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14315
