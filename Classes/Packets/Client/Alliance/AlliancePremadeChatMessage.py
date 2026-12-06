from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class AlliancePremadeChatMessage(AllianceClientMessage):
    """Silence AlliancePremadeChatMessage (14469)."""

    handler = AllianceHandlers.premadeChatToAlliance

    def decode(self):
        fields = {}
        fields["MessageDataRef"] = self.readDataReference()
        fields["Unknown1"] = self.tail(self.readVInt, 0)
        fields["TargetID"] = [0, 0]
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14469
