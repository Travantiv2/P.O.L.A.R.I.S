import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from system_controller import SystemController


class SystemControllerStorageTests(unittest.TestCase):
    def test_activity_slots_use_the_structured_service_and_report_failures(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            controller = SystemController(
                database_file=Path(temporary_directory) / "polaris.db"
            )
            failures = []
            controller.operationFailed.connect(failures.append)
            try:
                activity_id = controller.create_activity(
                    json.dumps({"title": "Controller activity"})
                )
                self.assertTrue(activity_id)
                self.assertEqual(
                    json.loads(controller.list_activities())[0]["title"],
                    "Controller activity",
                )
                self.assertEqual(
                    json.loads(controller.list_activity_history(activity_id))[0][
                        "action"
                    ],
                    "created",
                )
                self.assertTrue(controller.complete_activity(activity_id))
                self.assertEqual(
                    json.loads(controller.get_activity(activity_id))["status"],
                    "completed",
                )
                self.assertFalse(controller.complete_activity("missing-activity"))
                self.assertTrue(failures)
            finally:
                controller.close()

    def test_profile_and_settings_slots_use_the_structured_services(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_file = Path(temporary_directory) / "POLARIS" / "polaris-organizer.db"
            controller = SystemController(database_file=database_file)
            try:
                self.assertEqual(json.loads(controller.load_profile()), None)
                self.assertTrue(
                    controller.complete_onboarding(
                        "Local User", "America/New_York", "Auto", "#3989F5"
                    )
                )
                self.assertEqual(
                    json.loads(controller.load_profile()),
                    {
                        "display_name": "Local User",
                        "time_zone": "America/New_York",
                    },
                )
                self.assertEqual(
                    json.loads(controller.load_settings())["theme_mode"], "Auto"
                )
                self.assertRegex(
                    controller.get_current_time(), r"^\d{1,2}:\d{2} (AM|PM)$"
                )
                self.assertRegex(
                    controller.get_current_date(),
                    r"^[A-Z][a-z]+ \d{1,2}, \d{4}$",
                )
                self.assertTrue(
                    controller.save_settings(
                        json.dumps(
                            {
                                "date_format": "year_month_day",
                                "notifications_enabled": False,
                                "time_format": "24-hour",
                            }
                        )
                    )
                )
                self.assertEqual(
                    json.loads(controller.load_settings())["date_format"],
                    "year_month_day",
                )
                self.assertRegex(
                    controller.get_current_time(), r"^\d{2}:\d{2}$"
                )
                self.assertRegex(
                    controller.get_current_date(), r"^\d{4}-\d{2}-\d{2}$"
                )
                self.assertTrue(
                    controller.update_profile("Updated User", "Europe/London")
                )
                self.assertEqual(
                    json.loads(controller.load_profile())["time_zone"],
                    "Europe/London",
                )
                self.assertEqual(controller.dataDirectory, str(database_file.parent))
                self.assertTrue(controller.get_local_time_zone())
            finally:
                controller.close()

    def test_collection_writes_are_compact_and_persist_across_connections(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_file = Path(temporary_directory) / "polaris.db"
            controller = SystemController(database_file=database_file)
            try:
                self.assertTrue(
                    controller.save_collection(
                        "routines",
                        json.dumps([{"title": "A compact, local record"}]),
                    )
                )
            finally:
                controller.close()

            connection = sqlite3.connect(database_file)
            try:
                saved_value = connection.execute(
                    "SELECT value FROM collections WHERE name = 'routines'"
                ).fetchone()[0]
                user_version = connection.execute("PRAGMA user_version").fetchone()[0]
            finally:
                connection.close()

            self.assertEqual(saved_value, '[{"title":"A compact, local record"}]')
            self.assertEqual(user_version, 0)

            controller = SystemController(database_file=database_file)
            try:
                self.assertEqual(
                    json.loads(controller.load_collection("routines")),
                    [{"title": "A compact, local record"}],
                )
                self.assertEqual(controller.load_collection("activities"), "null")
            finally:
                controller.close()

    def test_rejects_invalid_collection_names_json_and_value_shapes(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            controller = SystemController(
                database_file=Path(temporary_directory) / "polaris.db"
            )
            try:
                self.assertEqual(controller.load_collection("unknown"), "null")
                self.assertFalse(controller.save_collection("unknown", "[]"))
                self.assertFalse(controller.save_collection("activities", "{"))
                self.assertFalse(controller.save_collection("activities", "{}"))
                self.assertEqual(controller.load_collection("activities"), "null")
            finally:
                controller.close()

    def test_clean_cutover_does_not_read_or_modify_the_previous_database(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            application_directory = Path(temporary_directory) / "POLARIS"
            application_directory.mkdir()
            previous_database = application_directory / "polaris.db"
            connection = sqlite3.connect(previous_database)
            try:
                connection.execute(
                    "CREATE TABLE collections (name TEXT PRIMARY KEY, value TEXT NOT NULL)"
                )
                connection.execute(
                    "INSERT INTO collections (name, value) VALUES ('activities', '[{\"title\":\"Old\"}]')"
                )
                connection.commit()
            finally:
                connection.close()

            with patch.dict("os.environ", {"LOCALAPPDATA": temporary_directory}):
                controller = SystemController()
                try:
                    self.assertEqual(controller.load_collection("activities"), "null")
                finally:
                    controller.close()
            self.assertTrue((application_directory / "polaris-organizer.db").is_file())

            connection = sqlite3.connect(previous_database)
            try:
                self.assertEqual(
                    connection.execute(
                        "SELECT value FROM collections WHERE name = 'activities'"
                    ).fetchone()[0],
                    '[{"title":"Old"}]',
                )
            finally:
                connection.close()


if __name__ == "__main__":
    unittest.main()
