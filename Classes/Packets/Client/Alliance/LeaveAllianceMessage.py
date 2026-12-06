from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class LeaveAllianceMessage(AllianceClientMessage):
    """Silence LeaveAllianceMessage (14308)."""

    handler = AllianceHandlers.leaveAlliance

    def decode(self):
        fields = {}
        hasID = self.tail(self.readBoolean, False)
        fields["AllianceID"] = self.tail(self.readLong) if hasID else None
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14308
