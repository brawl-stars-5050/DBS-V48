from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class JoinAllianceMessage(AllianceClientMessage):
    """Silence JoinAllianceMessage (14305)."""

    handler = AllianceHandlers.joinAlliance

    def decode(self):
        fields = {}
        fields["AllianceID"] = self.readLong()
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14305
