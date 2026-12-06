from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class SearchAlliancesMessage(AllianceClientMessage):
    """Silence SearchAlliancesMessage (14324)."""

    handler = AllianceHandlers.searchAlliances

    def decode(self):
        fields = {}
        fields["SearchTerm"] = self.readString() or ""
        fields["Filter152"] = self.tail(self.readInt, 0)
        fields["Filter156"] = self.tail(self.readInt, 0)
        fields["MaxResults"] = self.tail(self.readInt, 0)
        fields["Filter164"] = self.tail(self.readInt, 0)
        fields["FamilyFriendlyOnly"] = self.tail(self.readBoolean, False)
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14324
