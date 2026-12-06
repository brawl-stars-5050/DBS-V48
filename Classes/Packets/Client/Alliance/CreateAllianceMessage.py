from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class CreateAllianceMessage(AllianceClientMessage):
    """Silence CreateAllianceMessage (14301)."""

    handler = AllianceHandlers.createAlliance

    def decode(self):
        fields = {}
        fields["Name"] = self.readString()
        fields["Description"] = self.tail(self.readString, "")
        fields["BadgeRef"] = self.tail(self.readDataReference)
        fields["RegionRef"] = self.tail(self.readDataReference)
        fields["Type"] = self.tail(self.readVInt, 1)
        fields["RequiredTrophies"] = self.tail(self.readVInt, 0)
        fields["FamilyFriendly"] = self.tail(self.readBoolean, False)
        fields["UseGems"] = self.tail(self.readBoolean, False)
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14301
