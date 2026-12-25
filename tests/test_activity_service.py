import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from database import Database
from services.activity_service import ActivityNotFoundError, ActivityService
from services.project_service import ProjectService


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
            "tags": ["Exam prep", "Math", "math"],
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
        self.assertEqual(activity["tags"], ["Exam prep", "Math"])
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
        self.assertEqual(
            [row["id"] for row in self.service.list_activities(search="prep")],
            [activity_id],
        )
        self.assertEqual(self.service.list_activities(status="completed"), [])

    def test_activity_sort_orders_are_stable_and_validated(self):
        for title in ("Gamma", "Alpha", "Beta"):
            self.service.create_activity({"title": title})

        ascending = self.service.list_activities(sort_by="title")
        descending = self.service.list_activities(sort_by="title", descending=True)
        self.assertEqual([row["title"] for row in ascending], ["Alpha", "Beta", "Gamma"])
        self.assertEqual([row["title"] for row in descending], ["Gamma", "Beta", "Alpha"])
        self.service.create_activity(
            {"title": "Due first", "due_at_utc": "2026-01-01T10:00:00Z"}
        )
        for descending_due in (False, True):
            due_sorted = self.service.list_activities(
                sort_by="due_date", descending=descending_due
            )
            self.assertEqual(due_sorted[0]["title"], "Due first")
            self.assertIsNone(due_sorted[-1]["due_at_utc"])
        with self.assertRaises(ValueError):
            self.service.list_activities(sort_by="untrusted_sql")

    def test_project_and_subtask_links_validate_cycles_and_keep_parents(self):
        project_id = ProjectService(self.database).create_project("Portfolio")
        parent_id = self.service.create_activity(
            {"title": "Build portfolio", "project_id": project_id}
        )
        child_id = self.service.create_activity(
            {"title": "Prepare assets", "parent_activity_id": parent_id}
        )

        child = self.service.get_activity(child_id)
        self.assertEqual(child["project_id"], project_id)
        self.assertEqual(child["project_title"], "Portfolio")
        self.assertEqual(child["parent_activity_id"], parent_id)
        self.assertEqual(child["parent_title"], "Build portfolio")

        with self.assertRaisesRegex(ValueError, "cycle"):
            self.service.update_activity(
                parent_id,
                {
                    "title": "Build portfolio",
                    "project_id": project_id,
                    "parent_activity_id": child_id,
                },
            )
        self.assertIsNone(self.service.get_activity(parent_id)["parent_activity_id"])

        other_project_id = ProjectService(self.database).create_project("Other")
        with self.assertRaisesRegex(ValueError, "same project"):
            self.service.create_activity(
                {
                    "title": "Wrong project subtask",
                    "project_id": other_project_id,
                    "parent_activity_id": parent_id,
                }
            )
        with self.assertRaisesRegex(ValueError, "subtasks"):
            self.service.delete_activity(parent_id)
        self.assertEqual(self.service.get_activity(child_id)["title"], "Prepare assets")

    def test_update_completion_reopen_and_history_are_consistent(self):
        activity_id = self.service.create_activity(self.sample_activity())
        updated = self.sample_activity()
        updated["title"] = "Review linear algebra"
        updated["due_at_utc"] = "2026-12-26T11:00:00-05:00"
        updated["tags"] = ["Review", "Final"]
        self.service.update_activity(activity_id, updated)

        activity = self.service.get_activity(activity_id)
        self.assertEqual(activity["title"], "Review linear algebra")
        self.assertEqual(activity["tags"], ["Final", "Review"])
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

    def test_activity_timer_tracks_time_and_allows_only_one_running_timer(self):
        first_id = self.service.create_activity({"title": "First activity"})
        second_id = self.service.create_activity({"title": "Second activity"})
        start = "2026-12-25T14:00:00.000000Z"
        stop = "2026-12-25T14:05:30.000000Z"
        clock = [start]

        with patch("services.activity_service._utc_now", side_effect=lambda: clock[0]):
            self.service.start_activity_timer(first_id)
            active_timer = self.service.get_active_activity_timer()
            self.assertEqual(active_timer["activity_id"], first_id)
            self.assertEqual(active_timer["started_at_utc"], start)
            with self.assertRaisesRegex(ValueError, "running timer"):
                self.service.start_activity_timer(second_id)
            with self.assertRaisesRegex(ValueError, "Stop this activity"):
                self.service.delete_activity(first_id)
            clock[0] = stop
            self.assertEqual(self.service.stop_activity_timer(first_id), 330)

        activity = self.service.get_activity(first_id)
        self.assertEqual(activity["actual_seconds"], 330)
        self.assertIsNone(activity["active_timer_started_at_utc"])
        history = self.service.list_activity_history(first_id)
        self.assertEqual(
            [entry["action"] for entry in history],
            ["updated", "updated", "created"],
        )
        self.assertEqual(history[0]["details"], "Tracked 330 seconds.")
        stored_actions = [
            row[0]
            for row in self.database.connection.execute(
                """
                SELECT action FROM record_history
                WHERE record_type = 'activity' AND record_id = ?
                ORDER BY occurred_at, id
                """,
                (first_id,),
            )
        ]
        self.assertEqual(
            stored_actions, ["created", "timer_started", "timer_stopped"]
        )

    def test_completing_activity_stops_its_running_timer(self):
        activity_id = self.service.create_activity({"title": "Finish the report"})
        start = "2026-12-25T14:00:00.000000Z"
        stop = "2026-12-25T14:01:00.000000Z"
        clock = [start]

        with patch("services.activity_service._utc_now", side_effect=lambda: clock[0]):
            self.service.start_activity_timer(activity_id)
            clock[0] = stop
            self.service.complete_activity(activity_id)

        activity = self.service.get_activity(activity_id)
        self.assertEqual(activity["status"], "completed")
        self.assertEqual(activity["actual_seconds"], 60)
        self.assertIsNone(activity["active_timer_started_at_utc"])
        self.assertIsNone(self.service.get_active_activity_timer())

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
            {"title": "Bad tags", "tags": ["x" * 41]},
            {"title": "Bad tags", "tags": "not a list"},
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
