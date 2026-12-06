from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class TeamPremadeChatMessage(AllianceClientMessage):
    """Silence TeamPremadeChatMessage (14369)."""

    handler = AllianceHandlers.premadeChatToAlliance

    def decode(self):
        fields = {}
        # DBS has no team rooms, so like Silence's TeamPremadeChatReceived with no
        # team, the pin goes to the club stream.
        fields["MessageDataRef"] = self.readDataReference()
        hasTarget = self.tail(self.readBoolean, False)
        fields["TargetID"] = self.tail(self.readLong, [0, 0]) if hasTarget else [0, 0]
        fields["Unknown1"] = self.tail(self.readVInt, 0)
        fields["Unknown2"] = self.tail(self.readVInt, 0)
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14369
