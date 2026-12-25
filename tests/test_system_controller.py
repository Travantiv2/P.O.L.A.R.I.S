import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from system_controller import SystemController


class SystemControllerStorageTests(unittest.TestCase):
    def test_collection_writes_are_compact_and_persist_across_connections(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_file = Path(temporary_directory) / "polaris.db"
            controller = SystemController(database_file=database_file)
            self.assertTrue(
                controller.save_collection(
                    "activities",
                    json.dumps([{"title": "A compact, local record"}]),
                )
            )
            controller.close()

            connection = sqlite3.connect(database_file)
            try:
                saved_value = connection.execute(
                    "SELECT value FROM collections WHERE name = 'activities'"
                ).fetchone()[0]
                user_version = connection.execute("PRAGMA user_version").fetchone()[0]
            finally:
                connection.close()

            self.assertEqual(saved_value, '[{"title":"A compact, local record"}]')
            self.assertEqual(user_version, 0)

            controller = SystemController(database_file=database_file)
            try:
                self.assertEqual(
                    json.loads(controller.load_collection("activities")),
                    [{"title": "A compact, local record"}],
                )
                self.assertEqual(controller.load_collection("routines"), "null")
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
