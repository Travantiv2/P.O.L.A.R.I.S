import json
import sqlite3

from PySide6.QtCore import (
    QObject,
    Property,
    QDateTime,
    QTimeZone,
    Signal,
    Slot,
    qWarning,
)

from database import Database
from services.activity_service import ActivityService
from services.settings_service import ProfileService, SettingsService

DATE_FORMATS = {
    "month_day_year": "MMMM d, yyyy",
    "day_month_year": "d MMMM yyyy",
    "year_month_day": "yyyy-MM-dd",
}


class SystemController(QObject):
    operationFailed = Signal(str)
    profileChanged = Signal()
    activitiesChanged = Signal()

    COLLECTIONS = {"routines", "events", "courses", "projects"}

    def __init__(self, database_file=None):
        super().__init__()
        self._database = Database(database_file)
        self._connection = self._database.connection
        self._activity_service = ActivityService(self._database)
        self._settings_service = SettingsService(self._database)
        self._profile_service = ProfileService(self._database)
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

    @Property(str, constant=True)
    def dataDirectory(self):
        return str(self._database.path.parent)

    @Slot(result=str)
    def get_local_time_zone(self):
        time_zone = QTimeZone.systemTimeZoneId().toStdString()
        return time_zone or "UTC"

    @Slot(result=str)
    def load_settings(self):
        return json.dumps(self._settings_service.get_settings(), separators=(",", ":"))

    @Slot(str, result=bool)
    def save_settings(self, serialized_settings):
        try:
            values = json.loads(serialized_settings)
            if not isinstance(values, dict):
                raise ValueError("Settings must be an object.")
            self._settings_service.update_settings(values)
        except json.JSONDecodeError:
            message = "Settings data is invalid."
            qWarning(message)
            self.operationFailed.emit(message)
            return False
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S settings: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not save P.O.L.A.R.I.S settings: {error}")
            self.operationFailed.emit("Settings could not be saved to local storage.")
            return False
        return True

    @Slot(result=bool)
    def reset_settings(self):
        try:
            self._settings_service.reset_settings()
        except sqlite3.Error as error:
            qWarning(f"Could not reset P.O.L.A.R.I.S settings: {error}")
            self.operationFailed.emit("Settings could not be reset.")
            return False
        return True

    @Slot(result=str)
    def load_profile(self):
        return json.dumps(self._profile_service.get_profile(), separators=(",", ":"))

    @Slot(str, str, str, str, result=bool)
    def complete_onboarding(self, display_name, time_zone, theme_mode, accent_color):
        try:
            self._profile_service.complete_onboarding(
                display_name,
                time_zone,
                {"theme_mode": theme_mode, "accent_color": accent_color},
            )
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S onboarding data: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not save P.O.L.A.R.I.S onboarding data: {error}")
            self.operationFailed.emit("Your profile could not be saved locally.")
            return False
        self.profileChanged.emit()
        return True

    @Slot(str, str, result=bool)
    def update_profile(self, display_name, time_zone):
        try:
            self._profile_service.update_profile(display_name, time_zone)
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S profile data: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not save P.O.L.A.R.I.S profile: {error}")
            self.operationFailed.emit("Your profile could not be saved locally.")
            return False
        self.profileChanged.emit()
        return True

    @Slot(result=str)
    def list_activities(self):
        try:
            activities = self._activity_service.list_activities()
        except sqlite3.Error as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S activities: {error}")
            self.operationFailed.emit("Activities could not be loaded from local storage.")
            return ""
        return json.dumps(activities, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, result=str)
    def list_activity_history(self, activity_id):
        try:
            history = self._activity_service.list_activity_history(activity_id)
        except ValueError as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S activity history: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S activity history: {error}")
            self.operationFailed.emit("Activity history could not be loaded locally.")
            return ""
        return json.dumps(history, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, result=str)
    def get_activity(self, activity_id):
        try:
            activity = self._activity_service.get_activity(activity_id)
        except ValueError as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(str(error))
            return ""
        return json.dumps(activity, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, result=str)
    def create_activity(self, serialized_activity):
        try:
            payload = self._parse_activity_payload(serialized_activity)
            activity_id = self._activity_service.create_activity(payload)
        except json.JSONDecodeError:
            message = "Activity data is invalid."
            qWarning(message)
            self.operationFailed.emit(message)
            return ""
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not create P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit("The activity could not be saved locally.")
            return ""
        self.activitiesChanged.emit()
        return activity_id

    @Slot(str, str, result=bool)
    def update_activity(self, activity_id, serialized_activity):
        try:
            payload = self._parse_activity_payload(serialized_activity)
            self._activity_service.update_activity(activity_id, payload)
        except json.JSONDecodeError:
            message = "Activity data is invalid."
            qWarning(message)
            self.operationFailed.emit(message)
            return False
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S activity update: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not update P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit("The activity could not be updated locally.")
            return False
        self.activitiesChanged.emit()
        return True

    @Slot(str, result=bool)
    def complete_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.complete_activity(activity_id),
            "complete",
        )

    @Slot(str, result=bool)
    def reopen_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.reopen_activity(activity_id),
            "reopen",
        )

    @Slot(str, result=bool)
    def archive_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.archive_activity(activity_id),
            "archive",
        )

    @Slot(str, result=bool)
    def restore_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.restore_activity(activity_id),
            "restore",
        )

    @Slot(str, result=bool)
    def delete_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.delete_activity(activity_id),
            "delete",
        )

    @Slot(str, result=str)
    def duplicate_activity(self, activity_id):
        try:
            duplicate_id = self._activity_service.duplicate_activity(activity_id)
        except ValueError as error:
            qWarning(f"Could not duplicate P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not duplicate P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit("The activity could not be duplicated locally.")
            return ""
        self.activitiesChanged.emit()
        return duplicate_id

    @staticmethod
    def _parse_activity_payload(serialized_activity):
        payload = json.loads(serialized_activity)
        if not isinstance(payload, dict):
            raise ValueError("Activity data must be an object.")
        return payload

    def _run_activity_action(self, action, name):
        try:
            action()
        except ValueError as error:
            qWarning(f"Could not {name} P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not {name} P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(f"The activity could not be {name}d locally.")
            return False
        self.activitiesChanged.emit()
        return True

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

        if not isinstance(value, list):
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

    def _current_user_datetime(self):
        profile = self._profile_service.get_profile()
        time_zone = (
            profile["time_zone"]
            if profile is not None
            else self.get_local_time_zone()
        )
        return QDateTime.currentDateTime().toTimeZone(
            QTimeZone(time_zone.encode("utf-8"))
        )

    @Slot(result=str)
    def get_greeting(self):
        current_hour = self._current_user_datetime().time().hour()
        if current_hour < 12:
            return "Good Morning"
        if current_hour < 17:
            return "Good Afternoon"
        return "Good Evening"

    @Slot(result=str)
    def get_current_date(self):
        settings = self._settings_service.get_settings()
        date_format_key = settings["date_format"]
        if not isinstance(date_format_key, str):
            raise ValueError("The saved date format is invalid.")
        date_format = DATE_FORMATS[date_format_key]
        return self._current_user_datetime().toString(date_format)

    @Slot(result=str)
    def get_current_time(self):
        settings = self._settings_service.get_settings()
        time_format = "h:mm AP" if settings["time_format"] == "12-hour" else "HH:mm"
        return self._current_user_datetime().toString(time_format)


system_controller = SystemController()
