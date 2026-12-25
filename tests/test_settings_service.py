import tempfile
import unittest
from pathlib import Path

from database import Database
from services.settings_service import ProfileService, SettingsService


class SettingsServiceTests(unittest.TestCase):
    def test_settings_defaults_and_updates_persist_as_individual_values(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_file = Path(temporary_directory) / "polaris-organizer.db"
            database = Database(database_file)
            service = SettingsService(database)
            try:
                self.assertEqual(service.get_settings()["theme_mode"], "Dark")
                service.update_settings(
                    {
                        "theme_mode": "Auto",
                        "accent_color": "#18A999",
                        "notifications_enabled": False,
                    }
                )
                saved_rows = database.connection.execute(
                    "SELECT key, value FROM settings ORDER BY key"
                ).fetchall()
                self.assertEqual(
                    {row["key"]: row["value"] for row in saved_rows},
                    {
                        "accent_color": "#18A999",
                        "notifications_enabled": "false",
                        "theme_mode": "Auto",
                    },
                )
            finally:
                database.close()

            database = Database(database_file)
            try:
                saved = SettingsService(database).get_settings()
                self.assertEqual(saved["theme_mode"], "Auto")
                self.assertEqual(saved["accent_color"], "#18A999")
                self.assertFalse(saved["notifications_enabled"])
                self.assertEqual(saved["sound_enabled"], True)
            finally:
                database.close()

    def test_invalid_or_unknown_settings_are_rejected_without_partial_writes(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database = Database(Path(temporary_directory) / "polaris-organizer.db")
            service = SettingsService(database)
            try:
                for values in (
                    {"theme_mode": "neon"},
                    {"accent_color": "#123"},
                    {"sound_enabled": 1},
                    {"unknown_setting": True},
                ):
                    with self.subTest(values=values), self.assertRaises(ValueError):
                        service.update_settings(values)
                self.assertEqual(
                    database.connection.execute("SELECT COUNT(*) FROM settings").fetchone()[0],
                    0,
                )
            finally:
                database.close()

    def test_reset_restores_every_supported_setting_default(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database = Database(Path(temporary_directory) / "polaris-organizer.db")
            service = SettingsService(database)
            try:
                service.update_settings(
                    {
                        "theme_mode": "Light",
                        "accent_color": "#18A999",
                        "time_format": "24-hour",
                        "notifications_enabled": False,
                    }
                )
                service.reset_settings()
                self.assertEqual(
                    service.get_settings(),
                    {
                        "theme_mode": "Dark",
                        "accent_color": "#7547E8",
                        "time_format": "12-hour",
                        "date_format": "month_day_year",
                        "first_day_of_week": "Monday",
                        "notifications_enabled": True,
                        "sound_enabled": True,
                    },
                )
            finally:
                database.close()

    def test_onboarding_saves_profile_and_initial_preferences_atomically(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database = Database(Path(temporary_directory) / "polaris-organizer.db")
            profile_service = ProfileService(database)
            try:
                self.assertIsNone(profile_service.get_profile())
                profile_service.complete_onboarding(
                    "  Polaris User  ",
                    "America/New_York",
                    {"theme_mode": "Light", "accent_color": "#7547E8"},
                )
                self.assertEqual(
                    profile_service.get_profile(),
                    {
                        "display_name": "Polaris User",
                        "time_zone": "America/New_York",
                    },
                )
                self.assertEqual(
                    SettingsService(database).get_settings()["theme_mode"], "Light"
                )
                with self.assertRaisesRegex(ValueError, "already been created"):
                    profile_service.complete_onboarding(
                        "Another User",
                        "UTC",
                        {"theme_mode": "Dark", "accent_color": "#7547E8"},
                    )
                with self.assertRaises(ValueError):
                    profile_service.complete_onboarding(
                        "Invalid",
                        "not/a-time-zone",
                        {"theme_mode": "Dark", "accent_color": "#7547E8"},
                    )
            finally:
                database.close()

    def test_profile_updates_validate_required_fields_and_preserve_saved_profile(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database = Database(Path(temporary_directory) / "polaris-organizer.db")
            profile_service = ProfileService(database)
            try:
                profile_service.complete_onboarding(
                    "Pilot", "UTC", {"theme_mode": "Dark", "accent_color": "#7547E8"}
                )
                with self.assertRaisesRegex(ValueError, "display name"):
                    profile_service.update_profile(" ", "UTC")
                profile_service.update_profile("Navigator", "Europe/London")
                self.assertEqual(
                    profile_service.get_profile(),
                    {"display_name": "Navigator", "time_zone": "Europe/London"},
                )
            finally:
                database.close()


if __name__ == "__main__":
    unittest.main()
