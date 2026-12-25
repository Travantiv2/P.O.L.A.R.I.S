import json
import sqlite3
from datetime import datetime

from PySide6.QtCore import QObject, Slot, qWarning

from database import Database


class SystemController(QObject):
    COLLECTIONS = {"activities", "routines", "events", "courses", "projects", "preferences"}

    def __init__(self, database_file=None):
        super().__init__()
        self._database = Database(database_file)
        self._connection = self._database.connection
        try:
            with self._connection:
                self._connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS collections (
                        name TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    ) WITHOUT ROWID
                    """
                )
        except sqlite3.Error:
            self._database.close()
            raise

    @Slot(str, result=str)
    def load_collection(self, name):
        if name not in self.COLLECTIONS:
            qWarning(f"Unknown P.O.L.A.R.I.S collection: {name}")
            return "null"

        row = self._connection.execute(
            "SELECT value FROM collections WHERE name = ?", (name,)
        ).fetchone()
        return row[0] if row else "null"

    @Slot(str, str, result=bool)
    def save_collection(self, name, serialized_value):
        if name not in self.COLLECTIONS:
            qWarning(f"Unknown P.O.L.A.R.I.S collection: {name}")
            return False

        try:
            value = json.loads(serialized_value)
        except json.JSONDecodeError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S collection data: {error}")
            return False

        expected_type = dict if name == "preferences" else list
        if not isinstance(value, expected_type):
            qWarning(f"Invalid data type for P.O.L.A.R.I.S collection: {name}")
            return False

        compact_value = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
        try:
            with self._connection:
                self._connection.execute(
                    """
                    INSERT INTO collections (name, value)
                    VALUES (?, ?)
                    ON CONFLICT(name) DO UPDATE SET value = excluded.value
                    """,
                    (name, compact_value),
                )
        except sqlite3.Error as error:
            qWarning(f"Could not save P.O.L.A.R.I.S local data: {error}")
            return False

        return True

    @Slot()
    def close(self):
        self._database.close()

    @Slot()
    def initialize_system(self):
        print("P.O.L.A.R.I.S system initialized.")

    @Slot(result=str)
    def get_greeting(self):
        current_hour = datetime.now().hour
        if current_hour < 12:
            return "Good Morning"
        if current_hour < 17:
            return "Good Afternoon"
        return "Good Evening"

    @Slot(result=str)
    def get_current_date(self):
        return datetime.now().strftime("%B %d, %Y")

    @Slot(result=str)
    def get_current_time(self):
        return datetime.now().strftime("%I:%M %p")


system_controller = SystemController()
