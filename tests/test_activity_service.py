import tempfile
import unittest
from pathlib import Path

from database import Database
from services.activity_service import ActivityNotFoundError, ActivityService


class ActivityServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database = Database(
            Path(self.temporary_directory.name) / "polaris-organizer.db"
        )
        self.service = ActivityService(self.database)

    def tearDown(self):
        self.database.close()
        self.temporary_directory.cleanup()

    def sample_activity(self):
        return {
            "title": "Study linear algebra",
            "description": "Review eigenvectors.",
            "notes": "Start with chapter 4.",
            "category": "Learning",
            "priority": "high",
            "starts_at_utc": "2026-12-25T09:00:00-05:00",
            "due_at_utc": "2026-12-25T11:00:00-05:00",
            "estimated_minutes": 75,
        }

    def test_create_normalizes_data_and_supports_search_and_filters(self):
        activity_id = self.service.create_activity(self.sample_activity())

        activity = self.service.get_activity(activity_id)
        self.assertEqual(activity["title"], "Study linear algebra")
        self.assertEqual(activity["category"], "Learning")
        self.assertEqual(activity["priority"], "high")
        self.assertEqual(
            activity["starts_at_utc"], "2026-12-25T14:00:00.000000Z"
        )
        self.assertEqual(
            activity["due_at_utc"], "2026-12-25T16:00:00.000000Z"
        )
        self.assertEqual(activity["estimated_minutes"], 75)
        self.assertIsInstance(activity["is_overdue"], int)

        results = self.service.list_activities(
            search="eigenvectors", category="Learning", priority="high"
        )
        self.assertEqual([row["id"] for row in results], [activity_id])
        self.assertEqual(self.service.list_activities(status="completed"), [])

    def test_update_completion_reopen_and_history_are_consistent(self):
        activity_id = self.service.create_activity(self.sample_activity())
        updated = self.sample_activity()
        updated["title"] = "Review linear algebra"
        updated["due_at_utc"] = "2026-12-26T11:00:00-05:00"
        self.service.update_activity(activity_id, updated)

        activity = self.service.get_activity(activity_id)
        self.assertEqual(activity["title"], "Review linear algebra")
        self.assertEqual(
            activity["due_at_utc"], "2026-12-26T16:00:00.000000Z"
        )

        self.service.complete_activity(activity_id)
        self.service.complete_activity(activity_id)
        completed = self.service.get_activity(activity_id)
        self.assertEqual(completed["status"], "completed")
        self.assertIsNotNone(completed["completed_at"])

        self.service.reopen_activity(activity_id)
        reopened = self.service.get_activity(activity_id)
        self.assertEqual(reopened["status"], "open")
        self.assertIsNone(reopened["completed_at"])

        actions = [
            row[0]
            for row in self.database.connection.execute(
                "SELECT action FROM activity_history WHERE activity_id = ? ORDER BY occurred_at",
                (activity_id,),
            )
        ]
        self.assertEqual(actions, ["created", "rescheduled", "completed", "reopened"])

    def test_activity_history_is_available_newest_first_and_has_a_bounded_limit(self):
        activity_id = self.service.create_activity(self.sample_activity())
        self.service.complete_activity(activity_id)

        history = self.service.list_activity_history(activity_id)
        self.assertEqual([event["action"] for event in history], ["completed", "created"])
        self.assertEqual(history[0]["activity_title"], "Study linear algebra")
        self.assertEqual(
            [event["action"] for event in self.service.list_activity_history(activity_id, limit=1)],
            ["completed"],
        )
        with self.assertRaises(ValueError):
            self.service.list_activity_history(activity_id, limit=201)

    def test_archive_restore_duplicate_and_delete_keep_history(self):
        activity_id = self.service.create_activity(self.sample_activity())
        self.service.archive_activity(activity_id)
        self.assertEqual(self.service.get_activity(activity_id)["status"], "archived")
        self.service.restore_activity(activity_id)
        self.assertEqual(self.service.get_activity(activity_id)["status"], "open")

        duplicate_id = self.service.duplicate_activity(activity_id)
        duplicate = self.service.get_activity(duplicate_id)
        self.assertEqual(duplicate["title"], "Study linear algebra (copy)")
        self.assertEqual(duplicate["status"], "open")
        self.assertEqual(duplicate["notes"], "Start with chapter 4.")

        self.service.delete_activity(activity_id)
        with self.assertRaises(ActivityNotFoundError):
            self.service.get_activity(activity_id)

        deleted_history = self.database.connection.execute(
            """
            SELECT activity_id, activity_title, action
            FROM activity_history
            WHERE action = 'deleted'
            """
        ).fetchone()
        self.assertIsNone(deleted_history["activity_id"])
        self.assertEqual(deleted_history["activity_title"], "Study linear algebra")
        self.assertEqual(
            self.database.connection.execute(
                """
                SELECT action FROM record_history
                WHERE record_type = 'activity' AND record_id = ?
                ORDER BY occurred_at DESC
                LIMIT 1
                """,
                (activity_id,),
            ).fetchone()[0],
            "deleted",
        )

    def test_invalid_inputs_and_missing_records_do_not_write_partial_data(self):
        invalid_payloads = (
            {"title": "   "},
            {"title": "Untimed", "due_at_utc": "2026-12-25T11:00:00"},
            {
                "title": "Backwards",
                "starts_at_utc": "2026-12-26T11:00:00Z",
                "due_at_utc": "2026-12-25T11:00:00Z",
            },
            {"title": "Bad priority", "priority": "critical"},
            {"title": "Bad duration", "estimated_minutes": True},
            {"title": "Unexpected", "is_admin": True},
        )
        for payload in invalid_payloads:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                self.service.create_activity(payload)

        self.assertEqual(
            self.database.connection.execute("SELECT COUNT(*) FROM activities").fetchone()[0],
            0,
        )
        with self.assertRaises(ActivityNotFoundError):
            self.service.complete_activity("missing-id")
        with self.assertRaises(ValueError):
            self.service.list_activities(limit=501)


if __name__ == "__main__":
    unittest.main()
