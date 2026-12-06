from Classes.Messaging import Messaging

from Classes.Packets.PiranhaMessage import PiranhaMessage


class ChangeAvatarNameMessage(PiranhaMessage):
    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields):
        self.writeString(fields["Name"])
        self.writeBoolean(fields["NameSetByUser"])

    def decode(self):
        fields = {}
        fields["Name"] = self.readString()
        fields["NameSetByUser"] = self.readBoolean()
        super().decode(fields)
        return fields

    def execute(message, calling_instance, fields, cryptoInit):
        fields["Socket"] = calling_instance.client
        fields["Command"] = {"ID": 201}
        # keep the name so it shows up in club member lists / chat
        from Classes.Instances import AllianceHandlers
        player = calling_instance.player
        if fields.get("Name"):
            player.Name = fields["Name"]
            player.Registered = True
            player.save()
            AllianceHandlers.onNameChanged(player)
        Messaging.sendMessage(24111, fields, cryptoInit)

    def getMessageType(self):
        return 10212

    def getMessageVersion(self):
        return self.messageVersion