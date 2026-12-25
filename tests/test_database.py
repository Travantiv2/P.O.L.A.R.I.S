import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import Database, default_database_path


class DatabaseFoundationTests(unittest.TestCase):
    def test_initial_schema_is_relational_and_enforces_sqlite_integrity(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database = Database(Path(temporary_directory) / "polaris-organizer.db")
            try:
                tables = {
                    row["name"]
                    for row in database.connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    )
                }
                self.assertTrue(
                    {
                        "profile",
                        "settings",
                        "activities",
                        "activity_time_entries",
                        "learning_subjects",
                        "learning_sessions",
                        "routines",
                        "routine_occurrences",
                        "schedule_events",
                        "goals",
                        "milestones",
                        "reminders",
                        "notifications",
                        "attachments",
                    }.issubset(tables)
                )
                self.assertNotIn("collections", tables)
                self.assertEqual(
                    database.connection.execute("PRAGMA foreign_keys").fetchone()[0],
                    1,
                )
                self.assertEqual(
                    database.connection.execute("PRAGMA integrity_check").fetchone()[0],
                    "ok",
                )
                self.assertEqual(
                    database.connection.execute("PRAGMA user_version").fetchone()[0],
                    0,
                )
                with self.assertRaises(sqlite3.IntegrityError):
                    database.connection.execute(
                        """
                        INSERT INTO activities (id, project_id, title, created_at, updated_at)
                        VALUES ('orphan', 'missing-project', 'Task', 'now', 'now')
                        """
                    )
            finally:
                database.close()

    def test_nested_transactions_roll_back_as_one_unit(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database = Database(Path(temporary_directory) / "polaris-organizer.db")
            try:
                with self.assertRaisesRegex(RuntimeError, "abort"):
                    with database.transaction() as connection:
                        connection.execute(
                            """
                            INSERT INTO categories (id, entity_type, name, created_at)
                            VALUES ('category-1', 'activity', 'Study', 'now')
                            """
                        )
                        with database.transaction() as nested_connection:
                            nested_connection.execute(
                                """
                                INSERT INTO activities (
                                    id, category_id, title, created_at, updated_at
                                ) VALUES ('activity-1', 'category-1', 'Read', 'now', 'now')
                                """
                            )
                        raise RuntimeError("abort")

                self.assertEqual(
                    database.connection.execute("SELECT COUNT(*) FROM categories").fetchone()[0],
                    0,
                )
                self.assertEqual(
                    database.connection.execute("SELECT COUNT(*) FROM activities").fetchone()[0],
                    0,
                )
            finally:
                database.close()

    def test_only_one_learning_timer_can_be_running(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database = Database(Path(temporary_directory) / "polaris-organizer.db")
            try:
                database.connection.execute(
                    """
                    INSERT INTO learning_sessions (id, status, started_at_utc, created_at, updated_at)
                    VALUES ('session-1', 'running', '2026-01-01T10:00:00Z', 'now', 'now')
                    """
                )
                with self.assertRaises(sqlite3.IntegrityError):
                    database.connection.execute(
                        """
                        INSERT INTO learning_sessions (
                            id, status, started_at_utc, created_at, updated_at
                        ) VALUES ('session-2', 'running', '2026-01-01T10:01:00Z', 'now', 'now')
                        """
                    )
            finally:
                database.close()

    def test_default_database_uses_the_local_application_data_directory(self):
        with patch.dict("os.environ", {"LOCALAPPDATA": r"C:\Users\Example\AppData\Local"}):
            self.assertEqual(
                default_database_path(),
                Path(r"C:\Users\Example\AppData\Local") / "POLARIS" / "polaris-organizer.db",
            )

    def test_close_is_idempotent_and_blocks_reuse(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database = Database(Path(temporary_directory) / "polaris-organizer.db")
            database.close()
            database.close()
            with self.assertRaisesRegex(RuntimeError, "closed"):
                _ = database.connection


if __name__ == "__main__":
    unittest.main()
