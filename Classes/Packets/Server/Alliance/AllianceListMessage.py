from Classes.Packets.PiranhaMessage import PiranhaMessage
from Classes.Instances.AllianceManager import AllianceManager
from Classes.Instances.Classes.Alliance import encodeHeader


class AllianceListMessage(PiranhaMessage):
    """Silence SearchAlliancesResponseMessage (24310 is named AllianceListMessage in DBS). fields: SearchTerm, Alliances."""

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields, player=None):
        self.writeString(fields.get("SearchTerm", ""))
        alliances = fields.get("Alliances", [])
        self.writeVInt(len(alliances))
        for alliance in alliances:
            encodeHeader(self, alliance, AllianceManager.getOnlineCount(alliance))

    def decode(self):
        return {}

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 24310

    def getMessageVersion(self):
        return self.messageVersion
