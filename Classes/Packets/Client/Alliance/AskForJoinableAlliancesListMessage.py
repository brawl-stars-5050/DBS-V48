from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class AskForJoinableAlliancesListMessage(AllianceClientMessage):
    """Silence AskForJoinableAlliancesListMessage (14303)."""

    handler = AllianceHandlers.askForJoinableAllianceList

    def decode(self):
        fields = {}
        fields["Filter"] = self.tail(self.readVInt, 0)
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14303
