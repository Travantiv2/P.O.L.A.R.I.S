import tempfile
import unittest
from pathlib import Path

from database import Database
from services.activity_service import ActivityService
from services.project_service import ProjectNotFoundError, ProjectService


class ProjectServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database = Database(
            Path(self.temporary_directory.name) / "polaris-organizer.db"
        )
        self.service = ProjectService(self.database)

    def tearDown(self):
        self.database.close()
        self.temporary_directory.cleanup()

    def test_projects_persist_completion_and_history(self):
        project_id = self.service.create_project("Portfolio", "Build a portfolio.")
        project = self.service.list_projects()[0]
        self.assertEqual(project["id"], project_id)
        self.assertEqual(project["description"], "Build a portfolio.")
        self.assertEqual(project["status"], "active")

        self.service.set_project_completed(project_id, True)
        completed = self.service.list_projects()[0]
        self.assertEqual(completed["status"], "completed")
        self.assertIsNotNone(completed["completed_at"])

        self.service.set_project_completed(project_id, False)
        reopened = self.service.list_projects()[0]
        self.assertEqual(reopened["status"], "active")
        self.assertIsNone(reopened["completed_at"])
        actions = [
            row[0]
            for row in self.database.connection.execute(
                """
                SELECT action FROM record_history
                WHERE record_type = 'project' AND record_id = ?
                ORDER BY occurred_at, id
                """,
                (project_id,),
            )
        ]
        self.assertEqual(set(actions), {"created", "completed", "reopened"})
        self.assertEqual(len(actions), 3)

    def test_invalid_project_data_and_missing_ids_are_rejected(self):
        for title in ("", " "):
            with self.subTest(title=title), self.assertRaises(ValueError):
                self.service.create_project(title)
        with self.assertRaises(ValueError):
            self.service.create_project("Too long", "x" * 4001)
        with self.assertRaises(ProjectNotFoundError):
            self.service.set_project_completed("missing", True)
        with self.assertRaises(ValueError):
            self.service.set_project_completed("bad-boolean", 1)

    def test_project_update_and_delete_are_recorded(self):
        project_id = self.service.create_project("Draft")
        self.service.update_project(project_id, "Final", "Ready to ship.")
        project = self.service.list_projects()[0]
        self.assertEqual(project["title"], "Final")
        self.assertEqual(project["description"], "Ready to ship.")

        self.service.delete_project(project_id)
        self.assertEqual(self.service.list_projects(), [])
        actions = [
            row[0]
            for row in self.database.connection.execute(
                """
                SELECT action FROM record_history
                WHERE record_type = 'project' AND record_id = ?
                """,
                (project_id,),
            )
        ]
        self.assertEqual(set(actions), {"created", "updated", "deleted"})

    def test_project_delete_is_rejected_when_activities_are_linked(self):
        project_id = self.service.create_project("Active project")
        ActivityService(self.database).create_activity(
            {"title": "Linked activity", "project_id": project_id}
        )

        with self.assertRaisesRegex(ValueError, "activities"):
            self.service.delete_project(project_id)
        self.assertEqual(self.service.list_projects()[0]["activity_count"], 1)


if __name__ == "__main__":
    unittest.main()
