from Classes.Instances import AllianceHandlers
from Classes.Packets.Client.Alliance.AllianceClientMessage import AllianceClientMessage


class KickAllianceMemberMessage(AllianceClientMessage):
    """Silence KickAllianceMemberMessage (14307)."""

    handler = AllianceHandlers.kickAllianceMember

    def decode(self):
        fields = {}
        fields["AccountID"] = self.readLong()
        super().decode(fields)
        return fields

    def getMessageType(self):
        return 14307
