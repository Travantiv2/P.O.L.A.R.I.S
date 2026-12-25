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
                controller.create_activity(json.dumps({"title": "Zulu"}))
                controller.create_activity(json.dumps({"title": "Alpha"}))
                self.assertEqual(
                    [
                        activity["title"]
                        for activity in json.loads(
                            controller.query_activities("title", False)
                        )
                    ],
                    ["Alpha", "Controller activity", "Zulu"],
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

    def test_activity_dates_use_profile_timezone_and_reject_dst_transitions(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            controller = SystemController(
                database_file=Path(temporary_directory) / "polaris.db"
            )
            failures = []
            controller.operationFailed.connect(failures.append)
            try:
                self.assertTrue(
                    controller.complete_onboarding(
                        "Local User", "America/New_York", "Auto", "#7547E8"
                    )
                )
                self.assertEqual(
                    controller.get_activity_datetime_example(),
                    "December 25, 2026 9:00 AM",
                )
                activity_id = controller.create_activity(
                    json.dumps(
                        {
                            "title": "Local appointment",
                            "starts_at_local": "December 25, 2026 9:00 AM",
                            "due_at_local": "December 25, 2026 11:00 AM",
                        }
                    )
                )
                activity = json.loads(controller.get_activity(activity_id))
                self.assertEqual(
                    activity["starts_at_utc"], "2026-12-25T14:00:00.000000Z"
                )
                self.assertEqual(
                    controller.format_activity_datetime(activity["starts_at_utc"]),
                    "December 25, 2026 9:00 AM",
                )

                for local_time in (
                    "March 8, 2026 2:30 AM",
                    "November 1, 2026 1:30 AM",
                ):
                    with self.subTest(local_time=local_time):
                        self.assertEqual(
                            controller.create_activity(
                                json.dumps(
                                    {
                                        "title": "Invalid transition time",
                                        "starts_at_local": local_time,
                                    }
                                )
                            ),
                            "",
                        )
                        self.assertIn("ambiguous or invalid", failures[-1])

                self.assertTrue(
                    controller.save_settings(
                        json.dumps(
                            {
                                "date_format": "year_month_day",
                                "time_format": "24-hour",
                            }
                        )
                    )
                )
                self.assertEqual(
                    controller.format_activity_datetime(activity["starts_at_utc"]),
                    "2026-12-25 09:00",
                )
                self.assertTrue(
                    controller.create_activity(
                        json.dumps(
                            {
                                "title": "Open form after settings change",
                                "starts_at_local": "December 25, 2026 9:00 AM",
                            }
                        )
                    )
                )
            finally:
                controller.close()

    def test_activity_timer_controller_slots_expose_and_stop_the_active_timer(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            controller = SystemController(
                database_file=Path(temporary_directory) / "polaris.db"
            )
            try:
                activity_id = controller.create_activity(
                    json.dumps({"title": "Timed activity"})
                )
                self.assertTrue(controller.start_activity_timer(activity_id))
                timer = json.loads(controller.get_active_activity_timer())
                self.assertEqual(timer["activity_id"], activity_id)
                self.assertIsNotNone(
                    json.loads(controller.get_activity(activity_id))[
                        "active_timer_started_at_utc"
                    ]
                )
                self.assertTrue(controller.stop_activity_timer(activity_id))
                self.assertIsNone(json.loads(controller.get_active_activity_timer()))
                self.assertIsNone(
                    json.loads(controller.get_activity(activity_id))[
                        "active_timer_started_at_utc"
                    ]
                )
            finally:
                controller.close()

    def test_project_slots_use_relational_storage_and_remove_generic_collection_access(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            controller = SystemController(
                database_file=Path(temporary_directory) / "polaris.db"
            )
            try:
                project_id = controller.create_project("  Relational project  ", "")
                self.assertTrue(project_id)
                self.assertEqual(
                    json.loads(controller.list_projects())[0]["title"],
                    "Relational project",
                )
                self.assertTrue(controller.set_project_completed(project_id, True))
                self.assertEqual(
                    json.loads(controller.list_projects())[0]["status"], "completed"
                )
                self.assertTrue(
                    controller.update_project(project_id, "Updated project", "Details")
                )
                updated = json.loads(controller.list_projects())[0]
                self.assertEqual(updated["title"], "Updated project")
                self.assertEqual(updated["description"], "Details")
                failures = []
                controller.operationFailed.connect(failures.append)
                activity_id = controller.create_activity(
                    json.dumps(
                        {"title": "Project activity", "project_id": project_id}
                    )
                )
                self.assertTrue(activity_id)
                self.assertFalse(controller.delete_project(project_id))
                self.assertIn("activities", failures[-1])
                self.assertEqual(
                    json.loads(controller.list_projects())[0]["activity_count"], 1
                )
                self.assertTrue(controller.delete_activity(activity_id))
                self.assertTrue(controller.delete_project(project_id))
                self.assertEqual(json.loads(controller.list_projects()), [])
                self.assertFalse(controller.save_collection("projects", "[]"))
            finally:
                controller.close()

    def test_learning_slots_use_relational_storage_and_remove_course_collection(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            controller = SystemController(
                database_file=Path(temporary_directory) / "polaris.db"
            )
            failures = []
            controller.operationFailed.connect(failures.append)
            try:
                subject_id = controller.create_learning_subject("Science", "")
                self.assertTrue(subject_id)
                course_id = controller.create_course(
                    subject_id,
                    "Astronomy",
                    "Explore the night sky.",
                    "https://example.com/astronomy",
                )
                self.assertTrue(course_id)
                self.assertTrue(
                    controller.update_learning_subject(
                        subject_id, "Science and Space", "Updated description"
                    )
                )
                self.assertTrue(
                    controller.update_course(
                        course_id,
                        subject_id,
                        "Astronomy Foundations",
                        "Updated course description",
                        "https://example.com/astronomy-basics",
                        "in_progress",
                        35,
                    )
                )
                subjects = json.loads(controller.list_learning_subjects(False))
                self.assertEqual(subjects[0]["name"], "Science and Space")
                courses = json.loads(controller.list_courses())
                self.assertEqual(courses[0]["title"], "Astronomy Foundations")
                self.assertEqual(courses[0]["progress_percent"], 35)
                self.assertTrue(controller.set_course_status(course_id, "completed"))
                self.assertEqual(
                    json.loads(controller.list_courses())[0]["progress_percent"], 100
                )
                goal_id = controller.create_learning_goal(
                    "Learn constellations",
                    "Identify five.",
                    subject_id,
                    course_id,
                    "high",
                    "2027-01-31",
                )
                self.assertTrue(goal_id)
                self.assertEqual(
                    json.loads(controller.list_learning_goals(False))[0]["id"],
                    goal_id,
                )
                self.assertTrue(controller.set_learning_goal_progress(goal_id, 40))
                session_id = controller.start_learning_session(
                    "", course_id, goal_id, "Review star charts"
                )
                self.assertTrue(session_id)
                self.assertEqual(
                    json.loads(controller.get_active_learning_session())["id"],
                    session_id,
                )
                self.assertTrue(controller.pause_learning_session(session_id))
                self.assertEqual(
                    json.loads(controller.get_active_learning_session()), None
                )
                self.assertTrue(controller.resume_learning_session(session_id))
                self.assertTrue(controller.stop_learning_session(session_id))
                self.assertTrue(
                    controller.update_learning_session(
                        session_id, "Updated notes", "Good review."
                    )
                )
                history = json.loads(
                    controller.list_learning_session_history(session_id)
                )
                self.assertIn("paused", [entry["action"] for entry in history])
                manual_id = controller.log_learning_session(
                    30, "", course_id, goal_id, "Manual review", "Useful."
                )
                self.assertTrue(manual_id)
                self.assertTrue(
                    controller.update_manual_learning_session(
                        manual_id, "Edited manual review", "More useful.", 20
                    )
                )
                manual_record = next(
                    session
                    for session in json.loads(controller.list_learning_sessions(100))
                    if session["id"] == manual_id
                )
                self.assertEqual(manual_record["elapsed_seconds"], 1200)
                self.assertGreater(
                    json.loads(controller.get_learning_summary())[
                        "total_focus_seconds"
                    ],
                    0,
                )
                self.assertFalse(controller.save_collection("courses", "[]"))
                self.assertEqual(controller.load_collection("courses"), "null")
                self.assertFalse(controller.create_learning_subject(" ", ""))
                self.assertIn("subject name", failures[-1])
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
