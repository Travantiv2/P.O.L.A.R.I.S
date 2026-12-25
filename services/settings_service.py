import re
import sqlite3
from collections.abc import Mapping
from datetime import datetime, timezone

from PySide6.QtCore import QTimeZone

from database import Database


DEFAULT_SETTINGS: dict[str, object] = {
    "theme_mode": "Dark",
    "accent_color": "#7547E8",
    "time_format": "12-hour",
    "date_format": "month_day_year",
    "first_day_of_week": "Monday",
    "notifications_enabled": True,
    "sound_enabled": True,
}

_BOOLEAN_SETTINGS = {"notifications_enabled", "sound_enabled"}
_ALLOWED_VALUES = {
    "theme_mode": {"Dark", "Light", "Auto"},
    "time_format": {"12-hour", "24-hour"},
    "date_format": {"month_day_year", "day_month_year", "year_month_day"},
    "first_day_of_week": {
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    },
}
_ACCENT_COLOR = re.compile(r"#[0-9A-Fa-f]{6}\Z")
_DISPLAY_NAME_MAX_LENGTH = 64


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _validate_time_zone(time_zone: str) -> str:
    normalized = time_zone.strip()
    if not normalized or len(normalized) > 128:
        raise ValueError("Choose a valid time zone.")
    if not QTimeZone(normalized.encode("utf-8")).isValid():
        raise ValueError("Choose a valid time zone.")
    return normalized


def _encode_setting(key: str, value: object) -> str:
    if key in _BOOLEAN_SETTINGS:
        if type(value) is not bool:
            raise ValueError(f"{key} must be true or false.")
        return "true" if value else "false"

    if key == "accent_color":
        if not isinstance(value, str) or not _ACCENT_COLOR.fullmatch(value):
            raise ValueError("Choose a six-digit accent color.")
        return value.upper()

    if key in _ALLOWED_VALUES:
        if not isinstance(value, str) or value not in _ALLOWED_VALUES[key]:
            raise ValueError(f"Choose a supported value for {key}.")
        return value

    raise ValueError(f"Unknown P.O.L.A.R.I.S setting: {key}")


def _decode_setting(key: str, value: str) -> object:
    if key in _BOOLEAN_SETTINGS:
        if value not in {"true", "false"}:
            raise ValueError(f"Stored setting {key} has an invalid value.")
        return value == "true"
    return _encode_setting(key, value)


class SettingsRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    def read_all(self) -> dict[str, str]:
        rows = self._database.connection.execute(
            "SELECT key, value FROM settings ORDER BY key"
        )
        return {row["key"]: row["value"] for row in rows}

    @staticmethod
    def save_many(
        connection: sqlite3.Connection, values: Mapping[str, str], updated_at: str
    ) -> None:
        connection.executemany(
            """
            INSERT INTO settings (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """,
            ((key, value, updated_at) for key, value in values.items()),
        )


class ProfileRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    def get(self, connection: sqlite3.Connection | None = None) -> dict[str, str] | None:
        active_connection = (
            connection if connection is not None else self._database.connection
        )
        row = active_connection.execute(
            "SELECT display_name, time_zone FROM profile WHERE id = 1"
        ).fetchone()
        if row is None:
            return None
        return {"display_name": row["display_name"], "time_zone": row["time_zone"]}

    @staticmethod
    def insert(
        connection: sqlite3.Connection,
        display_name: str,
        time_zone: str,
        now: str,
    ) -> None:
        connection.execute(
            """
            INSERT INTO profile (id, display_name, time_zone, created_at, updated_at)
            VALUES (1, ?, ?, ?, ?)
            """,
            (display_name, time_zone, now, now),
        )

    @staticmethod
    def update(
        connection: sqlite3.Connection,
        display_name: str,
        time_zone: str,
        now: str,
    ) -> None:
        cursor = connection.execute(
            """
            UPDATE profile
            SET display_name = ?, time_zone = ?, updated_at = ?
            WHERE id = 1
            """,
            (display_name, time_zone, now),
        )
        if cursor.rowcount != 1:
            raise ValueError("The local profile does not exist.")


class SettingsService:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._repository = SettingsRepository(database)

    def get_settings(self) -> dict[str, object]:
        settings = DEFAULT_SETTINGS.copy()
        for key, stored_value in self._repository.read_all().items():
            if key not in DEFAULT_SETTINGS:
                raise ValueError(f"Stored setting {key} is not supported.")
            settings[key] = _decode_setting(key, stored_value)
        return settings

    @staticmethod
    def validate_updates(values: Mapping[str, object]) -> dict[str, str]:
        if not values:
            raise ValueError("No settings were provided.")
        return {key: _encode_setting(key, value) for key, value in values.items()}

    def update_settings(self, values: Mapping[str, object]) -> None:
        encoded = self.validate_updates(values)
        with self._database.transaction() as connection:
            self._repository.save_many(connection, encoded, _utc_now())

    def reset_settings(self) -> None:
        encoded = self.validate_updates(DEFAULT_SETTINGS)
        with self._database.transaction() as connection:
            self._repository.save_many(connection, encoded, _utc_now())


class ProfileService:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._profile_repository = ProfileRepository(database)
        self._settings_repository = SettingsRepository(database)

    def get_profile(self) -> dict[str, str] | None:
        return self._profile_repository.get()

    def complete_onboarding(
        self,
        display_name: str,
        time_zone: str,
        initial_settings: Mapping[str, object],
    ) -> None:
        normalized_name = self._validate_display_name(display_name)
        normalized_zone = _validate_time_zone(time_zone)
        encoded_settings = SettingsService.validate_updates(initial_settings)
        now = _utc_now()

        with self._database.transaction() as connection:
            if self._profile_repository.get(connection) is not None:
                raise ValueError("The local profile has already been created.")
            self._profile_repository.insert(
                connection, normalized_name, normalized_zone, now
            )
            self._settings_repository.save_many(connection, encoded_settings, now)

    def update_profile(self, display_name: str, time_zone: str) -> None:
        normalized_name = self._validate_display_name(display_name)
        normalized_zone = _validate_time_zone(time_zone)
        with self._database.transaction() as connection:
            self._profile_repository.update(
                connection, normalized_name, normalized_zone, _utc_now()
            )

    @staticmethod
    def _validate_display_name(display_name: str) -> str:
        normalized = display_name.strip()
        if not normalized:
            raise ValueError("Enter a display name.")
        if len(normalized) > _DISPLAY_NAME_MAX_LENGTH:
            raise ValueError(
                f"Display names must be {_DISPLAY_NAME_MAX_LENGTH} characters or fewer."
            )
        return normalized
