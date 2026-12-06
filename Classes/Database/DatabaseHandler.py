import json
import os
import threading

# Data folder lives next to Core.py: BSDS-48/Database/
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "Database"))


class _JsonTable:
    """A tiny thread-safe JSON key/value table (one file per table)."""

    def __init__(self, name):
        self.path = os.path.join(_ROOT, f"{name}.json")
        self.lock = threading.RLock()
        self.data = {}
        os.makedirs(_ROOT, exist_ok=True)
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                print(f"[DB] {self.path} is corrupt, starting empty (old file kept as .bak)")
                os.replace(self.path, self.path + ".bak")
                self.data = {}

    def get(self, key):
        with self.lock:
            value = self.data.get(str(key))
            return json.loads(json.dumps(value)) if value is not None else None

    def set(self, key, value):
        with self.lock:
            self.data[str(key)] = value
            self._flush()

    def delete(self, key):
        with self.lock:
            if self.data.pop(str(key), None) is not None:
                self._flush()

    def values(self):
        with self.lock:
            return json.loads(json.dumps(list(self.data.values())))

    def keys(self):
        with self.lock:
            return list(self.data.keys())

    def _flush(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)


class DatabaseHandler:
    players = _JsonTable("players")
    alliances = _JsonTable("alliances")

    @staticmethod
    def playerKey(playerID):
        return f"{playerID[0]}-{playerID[1]}"

    @staticmethod
    def loadPlayer(playerID):
        return DatabaseHandler.players.get(DatabaseHandler.playerKey(playerID))

    @staticmethod
    def savePlayer(playerID, data):
        DatabaseHandler.players.set(DatabaseHandler.playerKey(playerID), data)
