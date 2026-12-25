import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import Database
from services.learning_service import LearningService, LearningRecordNotFoundError


class LearningServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database = Database(
            Path(self.temporary_directory.name) / "polaris-organizer.db"
        )
        self.service = LearningService(self.database)

    def tearDown(self):
        self.database.close()
        self.temporary_directory.cleanup()

    def test_subjects_and_courses_persist_status_progress_and_history(self):
        subject_id = self.service.create_subject("  Mathematics  ", "Core skills")
        course_id = self.service.create_course(
            subject_id,
            "  Linear Algebra  ",
            "Vectors and matrices",
            "https://example.com/linear-algebra",
        )

        subject = self.service.list_subjects()[0]
        self.assertEqual(subject["id"], subject_id)
        self.assertEqual(subject["name"], "Mathematics")
        self.assertEqual(subject["course_count"], 1)

        course = self.service.list_courses()[0]
        self.assertEqual(course["id"], course_id)
        self.assertEqual(course["subject_name"], "Mathematics")
        self.assertEqual(course["title"], "Linear Algebra")
        self.assertEqual(course["status"], "not_started")
        self.assertEqual(course["progress_percent"], 0)

        self.service.update_course(
            course_id,
            subject_id,
            "Linear Algebra II",
            "Advanced topics",
            "https://example.com/advanced",
            "in_progress",
            45,
        )
        self.service.set_course_status(course_id, "completed")
        completed = self.service.list_courses()[0]
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["progress_percent"], 100)
        self.assertIsNotNone(completed["completed_at"])

        actions = [
            row[0]
            for row in self.database.connection.execute(
                """
                SELECT action FROM record_history
                WHERE record_type = 'course' AND record_id = ?
                ORDER BY occurred_at, id
                """,
                (course_id,),
            )
        ]
        self.assertEqual(set(actions), {"created", "updated", "completed"})
        self.assertEqual(len(actions), 3)

    def test_subject_validation_archive_restore_and_course_creation_rules(self):
        subject_id = self.service.create_subject("Physics")
        self.service.create_subject("Chemistry")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.service.create_subject("physics")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.service.update_subject(subject_id, "CHEMISTRY")

        self.service.set_subject_archived(subject_id, True)
        self.assertEqual(
            [
                subject["name"]
                for subject in self.service.list_subjects(include_archived=False)
            ],
            ["Chemistry"],
        )
        with self.assertRaisesRegex(ValueError, "active subject"):
            self.service.create_course(subject_id, "Mechanics")

        self.service.set_subject_archived(subject_id, False)
        course_id = self.service.create_course(subject_id, "Mechanics")
        self.assertEqual(self.service.list_courses()[0]["id"], course_id)

    def test_linked_learning_records_must_be_archived_not_deleted(self):
        subject_id = self.service.create_subject("Computer Science")
        course_id = self.service.create_course(subject_id, "Data Structures")
        session_id = "study-session"
        now = "2026-01-01T00:00:00.000000Z"
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO learning_sessions (
                    id, subject_id, course_id, status, started_at_utc,
                    created_at, updated_at
                ) VALUES (?, ?, ?, 'stopped', ?, ?, ?)
                """,
                (session_id, subject_id, course_id, now, now, now),
            )

        with self.assertRaisesRegex(ValueError, "Archive this course"):
            self.service.delete_course(course_id)
        with self.assertRaisesRegex(ValueError, "linked learning records"):
            self.service.delete_subject(subject_id)

        self.service.set_course_status(course_id, "archived")
        self.service.set_subject_archived(subject_id, True)
        self.assertEqual(self.service.list_subjects(include_archived=False), [])

    def test_empty_records_can_be_deleted_and_missing_records_are_reported(self):
        subject_id = self.service.create_subject("Writing")
        course_id = self.service.create_course(subject_id, "Technical Writing")
        self.service.delete_course(course_id)
        self.service.delete_subject(subject_id)
        self.assertEqual(self.service.list_courses(), [])
        self.assertEqual(self.service.list_subjects(), [])

        with self.assertRaises(LearningRecordNotFoundError):
            self.service.delete_course(course_id)
        with self.assertRaises(LearningRecordNotFoundError):
            self.service.delete_subject(subject_id)

    def test_invalid_course_text_status_progress_and_resource_url_are_rejected(self):
        subject_id = self.service.create_subject("Design")
        for title in ("", " "):
            with self.subTest(title=title), self.assertRaises(ValueError):
                self.service.create_course(subject_id, title)
        with self.assertRaisesRegex(ValueError, "http or https"):
            self.service.create_course(
                subject_id, "Color Theory", resource_url="file:///tmp"
            )

        course_id = self.service.create_course(subject_id, "Color Theory")
        with self.assertRaisesRegex(ValueError, "supported course status"):
            self.service.update_course(
                course_id, subject_id, "Color Theory", "", "", "unknown", 0
            )
        with self.assertRaisesRegex(ValueError, "whole number"):
            self.service.update_course(
                course_id, subject_id, "Color Theory", "", "", "in_progress", 101
            )

    def test_goal_progress_links_and_session_history_safeguard(self):
        subject_id = self.service.create_subject("Robotics")
        course_id = self.service.create_course(subject_id, "Control Systems")
        goal_id = self.service.create_goal(
            "Finish the control systems course",
            "Complete each module.",
            subject_id=subject_id,
            course_id=course_id,
            priority="high",
            target_date="2027-01-31",
        )
        goal = self.service.list_goals()[0]
        self.assertEqual(goal["id"], goal_id)
        self.assertEqual(goal["course_title"], "Control Systems")
        self.assertEqual(goal["priority"], "high")

        self.service.update_goal(
            goal_id,
            "Master control theory",
            "Include practice problems.",
            subject_id,
            course_id,
            "urgent",
            "2027-02-01",
            "active",
            35,
        )
        self.service.set_goal_progress(goal_id, 100)
        completed = self.service.list_goals()[0]
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["progress_percent"], 100)
        self.assertIsNotNone(completed["completed_at"])
        self.service.set_goal_progress(goal_id, 35)
        self.assertEqual(self.service.list_goals()[0]["status"], "active")

        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T10:00:00.000000Z",
        ):
            session_id = self.service.start_session(
                course_id=course_id, learning_goal_id=goal_id
            )
        with self.assertRaisesRegex(ValueError, "study-session history"):
            self.service.delete_goal(goal_id)

        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T10:01:00.000000Z",
        ):
            self.service.stop_session(session_id)
        self.service.delete_session(session_id)
        self.service.delete_goal(goal_id)
        self.assertEqual(self.service.list_goals(), [])

    def test_running_session_survives_restart_and_pause_resume_accumulates_focus(self):
        session_id = self._start_session_at("2026-12-25T09:00:00.000000Z")
        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T09:05:00.000000Z",
        ), self.assertRaisesRegex(ValueError, "running study session"):
            self.service.start_session()
        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T08:59:00.000000Z",
        ), self.assertRaisesRegex(ValueError, "clock moved backwards"):
            self.service.pause_session(session_id)
        active = self.service.get_active_session()
        self.assertIsNotNone(active)
        assert active is not None
        self.assertEqual(active["id"], session_id)
        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T09:10:00.000000Z",
        ):
            self.service.pause_session(session_id)
        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T09:30:00.000000Z",
        ):
            self.service.resume_session(session_id)

        database_path = self.database.path
        self.database.close()
        self.database = Database(database_path)
        self.service = LearningService(self.database)
        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T09:50:00.000000Z",
        ):
            active = self.service.get_active_session()
        assert active is not None
        self.assertEqual(active["id"], session_id)
        self.assertEqual(active["elapsed_seconds"], 1800)

        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T10:00:00.000000Z",
        ):
            self.service.stop_session(session_id)
            session = self.service.list_sessions()[0]
            summary = self.service.get_learning_summary()
        self.assertEqual(session["status"], "stopped")
        self.assertEqual(session["elapsed_seconds"], 2400)
        self.assertEqual(summary["today_focus_seconds"], 2400)
        self.assertEqual(
            [row["action"] for row in self.service.list_session_history(session_id)],
            ["started", "paused", "resumed", "stopped"],
        )
        with self.assertRaisesRegex(ValueError, "manually logged"):
            self.service.update_session(
                session_id, "", "", duration_minutes=10
            )

    def test_focus_and_break_segments_exclude_break_time_from_totals(self):
        session_id = self._start_session_at("2026-12-25T09:00:00.000000Z")
        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T09:15:00.000000Z",
        ):
            self.service.start_break(session_id)
        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T09:30:00.000000Z",
        ):
            active = self.service.get_active_session()
            assert active is not None
            self.assertEqual(active["active_segment_type"], "break")
            self.assertEqual(active["elapsed_seconds"], 900)
            self.service.end_break(session_id)
        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T09:45:00.000000Z",
        ):
            self.service.stop_session(session_id)
            summary = self.service.get_learning_summary()
        self.assertEqual(summary["total_focus_seconds"], 1800)
        self.assertEqual(summary["today_focus_seconds"], 1800)

    def test_manual_session_validation_editing_and_delete_history(self):
        with patch(
            "services.learning_service._utc_now",
            return_value="2026-12-25T12:00:00.000000Z",
        ):
            session_id = self.service.log_session(
                45, notes="Practice", reflection="Focused work."
            )
        session = self.service.list_sessions()[0]
        self.assertEqual(session["elapsed_seconds"], 2700)
        self.assertEqual(session["started_at_utc"], "2026-12-25T11:15:00.000000Z")
        self.service.update_session(
            session_id, "Revised notes", "Good focus.", duration_minutes=30
        )
        updated = self.service.list_sessions()[0]
        self.assertEqual(updated["notes"], "Revised notes")
        self.assertEqual(updated["elapsed_seconds"], 1800)
        self.assertEqual(updated["started_at_utc"], "2026-12-25T11:30:00.000000Z")
        with self.assertRaisesRegex(ValueError, "1 to 1440"):
            self.service.log_session(0)
        self.service.delete_session(session_id)
        actions = [
            row["action"]
            for row in self.database.connection.execute(
                """
                SELECT action FROM record_history
                WHERE record_type = 'learning_session' AND record_id = ?
                ORDER BY occurred_at, id
                """,
                (session_id,),
            )
        ]
        self.assertEqual(set(actions), {"manual_log", "updated", "deleted"})

    def test_focus_totals_split_sessions_at_utc_day_month_and_year_boundaries(self):
        with patch(
            "services.learning_service._utc_now",
            return_value="2027-01-01T00:15:00.000000Z",
        ):
            self.service.log_session(30)
            summary = self.service.get_learning_summary()
        self.assertEqual(summary["total_focus_seconds"], 1800)
        self.assertEqual(summary["today_focus_seconds"], 900)
        self.assertEqual(summary["week_focus_seconds"], 1800)
        self.assertEqual(summary["month_focus_seconds"], 900)
        self.assertEqual(summary["year_focus_seconds"], 900)

    def _start_session_at(self, timestamp):
        with patch("services.learning_service._utc_now", return_value=timestamp):
            return self.service.start_session()


if __name__ == "__main__":
    unittest.main()
