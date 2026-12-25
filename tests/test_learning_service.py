import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
