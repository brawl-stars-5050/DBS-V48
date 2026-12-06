import threading


class ClientsManager:
    """Online players. Each entry keeps the socket (as before) plus the
    Connection, so club broadcasts can reach other players with their own
    crypto state (port of Silence's LogicServerListener online lookup)."""

    PlayersList = {}
    _lock = threading.RLock()

    def AddPlayer(playerID, socket, connection=None):
        with ClientsManager._lock:
            if ClientsManager.PlayersList.keys().__contains__(playerID[1]):
                ClientsManager.RemovePlayer(playerID)
            ClientsManager.PlayersList[playerID[1]] = {"Socket": socket, "Connection": connection, "ID": list(playerID)}

    def RemovePlayer(PlayerID):
        with ClientsManager._lock:
            try:
                ClientsManager.PlayersList.pop(PlayerID[1])
            except KeyError:
                print(f"Cannot remove socket with id: {PlayerID} Reason: {PlayerID} is not in the list.")

    def GetAll():
        return ClientsManager.PlayersList

    def GetCount():
        return len(ClientsManager.PlayersList)

    def GetConnection(playerID):
        with ClientsManager._lock:
            entry = ClientsManager.PlayersList.get(playerID[1])
            if entry is None or entry.get("ID") != list(playerID):
                return None
            return entry.get("Connection")

    def IsOnline(playerID):
        return ClientsManager.GetConnection(playerID) is not None

    def SendToPlayer(playerID, messageType, fields=None):
        """Send a server message to another online player. Returns True if sent."""
        from Classes.Messaging import Messaging
        connection = ClientsManager.GetConnection(playerID)
        if connection is None or getattr(connection, "cryptoInit", None) is None:
            return False
        payload = dict(fields or {})
        payload["Socket"] = connection.client
        Messaging.sendMessage(messageType, payload, connection.cryptoInit, connection.player)
        return True
