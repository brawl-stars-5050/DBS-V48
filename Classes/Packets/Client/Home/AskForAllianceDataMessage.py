from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class AskForAllianceDataMessage(AllianceClientMessage):
    """Silence AskForAllianceDataMessage (14302): Long alliance id, optional Long context account."""

    handler = AllianceHandlers.askForAllianceData

    def decode(self):
        fields = {}
        fields["AllianceID"] = self.readLong()
        hasContext = self.tail(self.readBoolean, False)
        fields["ContextAccountID"] = self.tail(self.readLong) if hasContext else None
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14302
