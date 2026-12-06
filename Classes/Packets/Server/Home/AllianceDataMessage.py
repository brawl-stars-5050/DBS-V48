from Classes.Packets.PiranhaMessage import PiranhaMessage
from Classes.Instances.AllianceManager import AllianceManager
from Classes.Instances.Classes.Alliance import encodeAlliance


class AllianceDataMessage(PiranhaMessage):
    """Silence AllianceDataMessage. fields: Alliance (snapshot), IsMyAlliance."""

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields, player=None):
        alliance = fields["Alliance"]
        # The "this is my club" flag is always sent as False. With it set, the v48
        # client crashes on its own club's details (it expects own-club data that
        # Silence's newer client does not have). The client still knows its own
        # club from MyAllianceMessage. Silence fills the field as IsMyAlliance.
        self.writeBoolean(False)
        encodeAlliance(self, alliance, AllianceManager.getOnlineCount(alliance))

    def decode(self):
        return {}

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 24301

    def getMessageVersion(self):
        return self.messageVersion
