"""
Club client commands ported from Silence
(HashCore.Laser.Logic/Protocol/Command/Home/Client/ClientSeenCommands.cs and ClientShopCommands.cs).

In Silence all three are acknowledgements: they are decoded and Execute() returns 0.
Their ids come from Silence's newer client; the v48 client's command table ends at 542,
so a v48 client is not expected to send them. They are registered so the decode stays
correct if a newer build ever does.
"""
from Classes.Commands.LogicCommand import LogicCommand


class _NoOpClientCommand(LogicCommand):
    vintCount = 0
    commandType = 0

    def __init__(self, commandData):
        super().__init__(commandData)

    def encode(self, fields):
        LogicCommand.encode(self, fields)
        for i in range(self.vintCount):
            self.writeVInt(fields.get(f"Value{i + 1}", 0))
        return self.messagePayload

    def decode(self, calling_instance):
        fields = {}
        LogicCommand.decode(calling_instance, fields, False)
        for i in range(self.vintCount):
            fields[f"Value{i + 1}"] = calling_instance.readVInt()
        LogicCommand.parseFields(fields)
        return fields

    def execute(self, calling_instance, fields, cryptoInit=None):
        return 0

    def getCommandType(self):
        return self.commandType


class LogicJoinClubEventSeenCommand(_NoOpClientCommand):
    """587: club event seen. Three VInts."""
    vintCount = 3
    commandType = 587


class LogicJoinMoreActiveClubActionCommand(_NoOpClientCommand):
    """589: 'join a more active club' action. Four VInts."""
    vintCount = 4
    commandType = 589


class LogicAlliancePiggyBankTicketsSeenCommand(_NoOpClientCommand):
    """590: club piggy bank tickets seen. No fields of its own."""
    vintCount = 0
    commandType = 590
