import json
import sqlite3

from PySide6.QtCore import (
    QObject,
    Property,
    QDate,
    QDateTime,
    QTime,
    QTimeZone,
    Signal,
    Slot,
    Qt,
    qWarning,
)

from database import Database
from services.activity_service import ActivityService
from services.learning_service import LearningService
from services.project_service import ProjectService
from services.settings_service import ProfileService, SettingsService

DATE_FORMATS = {
    "month_day_year": "MMMM d, yyyy",
    "day_month_year": "d MMMM yyyy",
    "year_month_day": "yyyy-MM-dd",
}


class SystemController(QObject):
    operationFailed = Signal(str)
    profileChanged = Signal()
    settingsChanged = Signal()
    activitiesChanged = Signal()
    learningChanged = Signal()
    projectsChanged = Signal()

    COLLECTIONS = {"routines", "events"}

    def __init__(self, database_file=None):
        super().__init__()
        self._database = Database(database_file)
        self._connection = self._database.connection
        self._activity_service = ActivityService(self._database)
        self._learning_service = LearningService(self._database)
        self._project_service = ProjectService(self._database)
        self._settings_service = SettingsService(self._database)
        self._profile_service = ProfileService(self._database)
        try:
            with self._connection:
                self._connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS collections (
                        name TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    ) WITHOUT ROWID
                    """
                )
        except sqlite3.Error:
            self._database.close()
            raise

    @Property(str, constant=True)
    def dataDirectory(self):
        return str(self._database.path.parent)

    @Slot(result=str)
    def get_local_time_zone(self):
        time_zone = QTimeZone.systemTimeZoneId().toStdString()
        return time_zone or "UTC"

    @Slot(result=str)
    def load_settings(self):
        return json.dumps(self._settings_service.get_settings(), separators=(",", ":"))

    @Slot(str, result=bool)
    def save_settings(self, serialized_settings):
        try:
            values = json.loads(serialized_settings)
            if not isinstance(values, dict):
                raise ValueError("Settings must be an object.")
            self._settings_service.update_settings(values)
        except json.JSONDecodeError:
            message = "Settings data is invalid."
            qWarning(message)
            self.operationFailed.emit(message)
            return False
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S settings: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not save P.O.L.A.R.I.S settings: {error}")
            self.operationFailed.emit("Settings could not be saved to local storage.")
            return False
        self.settingsChanged.emit()
        return True

    @Slot(result=bool)
    def reset_settings(self):
        try:
            self._settings_service.reset_settings()
        except sqlite3.Error as error:
            qWarning(f"Could not reset P.O.L.A.R.I.S settings: {error}")
            self.operationFailed.emit("Settings could not be reset.")
            return False
        self.settingsChanged.emit()
        return True

    @Slot(result=str)
    def load_profile(self):
        return json.dumps(self._profile_service.get_profile(), separators=(",", ":"))

    @Slot(str, str, str, str, result=bool)
    def complete_onboarding(self, display_name, time_zone, theme_mode, accent_color):
        try:
            self._profile_service.complete_onboarding(
                display_name,
                time_zone,
                {"theme_mode": theme_mode, "accent_color": accent_color},
            )
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S onboarding data: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not save P.O.L.A.R.I.S onboarding data: {error}")
            self.operationFailed.emit("Your profile could not be saved locally.")
            return False
        self.profileChanged.emit()
        return True

    @Slot(str, str, result=bool)
    def update_profile(self, display_name, time_zone):
        try:
            self._profile_service.update_profile(display_name, time_zone)
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S profile data: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not save P.O.L.A.R.I.S profile: {error}")
            self.operationFailed.emit("Your profile could not be saved locally.")
            return False
        self.profileChanged.emit()
        return True

    def _activity_time_zone(self):
        profile = self._profile_service.get_profile()
        time_zone_id = (
            profile["time_zone"] if profile is not None else self.get_local_time_zone()
        )
        return QTimeZone(time_zone_id.encode("utf-8"))

    def _activity_datetime_formats(self):
        settings = self._settings_service.get_settings()
        date_format_key = settings["date_format"]
        if not isinstance(date_format_key, str) or date_format_key not in DATE_FORMATS:
            raise ValueError("The saved activity date format is invalid.")
        time_format_key = settings["time_format"]
        if time_format_key == "12-hour":
            time_format = "h:mm AP"
        elif time_format_key == "24-hour":
            time_format = "HH:mm"
        else:
            raise ValueError("The saved activity time format is invalid.")
        return DATE_FORMATS[date_format_key], time_format

    def _activity_datetime_pattern(self):
        date_format, time_format = self._activity_datetime_formats()
        return f"{date_format} {time_format}"

    def _parse_formatted_activity_datetime(self, value):
        current_formats = self._activity_datetime_formats()
        supported_formats = [current_formats]
        for date_format in DATE_FORMATS.values():
            for time_format in ("h:mm AP", "HH:mm"):
                if (date_format, time_format) not in supported_formats:
                    supported_formats.append((date_format, time_format))
        for date_format, time_format in supported_formats:
            if time_format == "h:mm AP":
                try:
                    date_text, time_value, meridiem = value.rsplit(" ", 2)
                except ValueError:
                    continue
                time_text = f"{time_value} {meridiem}"
            else:
                try:
                    date_text, time_text = value.rsplit(" ", 1)
                except ValueError:
                    continue
            date = QDate.fromString(date_text, date_format)
            time = QTime.fromString(time_text, time_format)
            if date.isValid() and time.isValid():
                return date, time
        return None

    @Slot(result=str)
    def get_activity_time_zone(self):
        return self._activity_time_zone().id().toStdString()

    @Slot(result=str)
    def get_activity_datetime_example(self):
        example = QDateTime(
            QDate(2026, 12, 25),
            QTime(9, 0),
            self._activity_time_zone(),
            QDateTime.TransitionResolution.Reject,
        )
        return example.toString(self._activity_datetime_pattern())

    @Slot(str, result=str)
    def format_activity_datetime(self, utc_value):
        if not utc_value:
            return ""
        parsed = QDateTime.fromString(utc_value, Qt.DateFormat.ISODateWithMs)
        if not parsed.isValid():
            message = "A saved activity date and time is invalid."
            qWarning(message)
            self.operationFailed.emit(message)
            return ""
        return parsed.toTimeZone(self._activity_time_zone()).toString(
            self._activity_datetime_pattern()
        )

    @Slot(result=str)
    def list_activities(self):
        try:
            activities = self._activity_service.list_activities()
        except sqlite3.Error as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S activities: {error}")
            self.operationFailed.emit("Activities could not be loaded from local storage.")
            return ""
        return json.dumps(activities, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, bool, result=str)
    def query_activities(self, sort_by, descending):
        try:
            activities = self._activity_service.list_activities(
                sort_by=sort_by, descending=descending, limit=500
            )
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S activity query: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not query P.O.L.A.R.I.S activities: {error}")
            self.operationFailed.emit("Activities could not be loaded from local storage.")
            return ""
        return json.dumps(activities, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, result=str)
    def list_activity_history(self, activity_id):
        try:
            history = self._activity_service.list_activity_history(activity_id)
        except ValueError as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S activity history: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S activity history: {error}")
            self.operationFailed.emit("Activity history could not be loaded locally.")
            return ""
        return json.dumps(history, separators=(",", ":"), ensure_ascii=False)

    @Slot(result=str)
    def list_projects(self):
        try:
            projects = self._project_service.list_projects()
        except sqlite3.Error as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S projects: {error}")
            self.operationFailed.emit("Projects could not be loaded from local storage.")
            return ""
        return json.dumps(projects, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, str, result=str)
    def create_project(self, title, description):
        try:
            project_id = self._project_service.create_project(title, description)
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S project: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not create P.O.L.A.R.I.S project: {error}")
            self.operationFailed.emit("The project could not be saved locally.")
            return ""
        self.projectsChanged.emit()
        return project_id

    @Slot(str, bool, result=bool)
    def set_project_completed(self, project_id, completed):
        try:
            self._project_service.set_project_completed(project_id, completed)
        except ValueError as error:
            qWarning(f"Could not update P.O.L.A.R.I.S project: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not update P.O.L.A.R.I.S project: {error}")
            self.operationFailed.emit("The project could not be updated locally.")
            return False
        self.projectsChanged.emit()
        return True

    @Slot(str, str, str, result=bool)
    def update_project(self, project_id, title, description):
        try:
            self._project_service.update_project(project_id, title, description)
        except ValueError as error:
            qWarning(f"Could not update P.O.L.A.R.I.S project: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not update P.O.L.A.R.I.S project: {error}")
            self.operationFailed.emit("The project could not be updated locally.")
            return False
        self.projectsChanged.emit()
        self.activitiesChanged.emit()
        return True

    @Slot(str, result=bool)
    def delete_project(self, project_id):
        try:
            self._project_service.delete_project(project_id)
        except ValueError as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S project: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S project: {error}")
            self.operationFailed.emit("The project could not be deleted locally.")
            return False
        self.projectsChanged.emit()
        return True

    @Slot(bool, result=str)
    def list_learning_subjects(self, include_archived):
        try:
            subjects = self._learning_service.list_subjects(
                include_archived=include_archived
            )
        except ValueError as error:
            qWarning(f"Could not list P.O.L.A.R.I.S learning subjects: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not list P.O.L.A.R.I.S learning subjects: {error}")
            self.operationFailed.emit("Subjects could not be loaded locally.")
            return ""
        return json.dumps(subjects, separators=(",", ":"), ensure_ascii=False)

    @Slot(result=str)
    def list_courses(self):
        try:
            courses = self._learning_service.list_courses()
        except sqlite3.Error as error:
            qWarning(f"Could not list P.O.L.A.R.I.S courses: {error}")
            self.operationFailed.emit("Courses could not be loaded locally.")
            return ""
        return json.dumps(courses, separators=(",", ":"), ensure_ascii=False)

    @Slot(bool, result=str)
    def list_learning_goals(self, include_archived):
        try:
            goals = self._learning_service.list_goals(
                include_archived=include_archived
            )
        except ValueError as error:
            qWarning(f"Could not list P.O.L.A.R.I.S learning goals: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not list P.O.L.A.R.I.S learning goals: {error}")
            self.operationFailed.emit("Learning goals could not be loaded locally.")
            return ""
        return json.dumps(goals, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, str, str, str, str, str, result=str)
    def create_learning_goal(
        self, title, description, subject_id, course_id, priority, target_date
    ):
        try:
            goal_id = self._learning_service.create_goal(
                title,
                description,
                subject_id=subject_id or None,
                course_id=course_id or None,
                priority=priority,
                target_date=target_date or None,
            )
        except ValueError as error:
            qWarning(f"Could not create P.O.L.A.R.I.S learning goal: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not create P.O.L.A.R.I.S learning goal: {error}")
            self.operationFailed.emit("The learning goal could not be saved locally.")
            return ""
        self.learningChanged.emit()
        return goal_id

    @Slot(str, str, str, str, str, str, str, str, int, result=bool)
    def update_learning_goal(
        self,
        goal_id,
        title,
        description,
        subject_id,
        course_id,
        priority,
        target_date,
        status,
        progress_percent,
    ):
        try:
            self._learning_service.update_goal(
                goal_id,
                title,
                description,
                subject_id or None,
                course_id or None,
                priority,
                target_date or None,
                status,
                progress_percent,
            )
        except ValueError as error:
            qWarning(f"Could not update P.O.L.A.R.I.S learning goal: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not update P.O.L.A.R.I.S learning goal: {error}")
            self.operationFailed.emit("The learning goal could not be updated locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, int, result=bool)
    def set_learning_goal_progress(self, goal_id, progress_percent):
        try:
            self._learning_service.set_goal_progress(goal_id, progress_percent)
        except ValueError as error:
            qWarning(f"Could not update P.O.L.A.R.I.S goal progress: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not update P.O.L.A.R.I.S goal progress: {error}")
            self.operationFailed.emit("Goal progress could not be saved locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, str, result=bool)
    def set_learning_goal_status(self, goal_id, status):
        try:
            self._learning_service.set_goal_status(goal_id, status)
        except ValueError as error:
            qWarning(f"Could not change P.O.L.A.R.I.S goal status: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not change P.O.L.A.R.I.S goal status: {error}")
            self.operationFailed.emit("The learning goal status could not be saved.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, result=bool)
    def delete_learning_goal(self, goal_id):
        try:
            self._learning_service.delete_goal(goal_id)
        except ValueError as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S learning goal: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S learning goal: {error}")
            self.operationFailed.emit("The learning goal could not be deleted locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(result=str)
    def get_active_learning_session(self):
        try:
            session = self._learning_service.get_active_session()
        except (ValueError, sqlite3.Error) as error:
            qWarning(f"Could not retrieve the active P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit("The active study session could not be loaded.")
            return ""
        return json.dumps(session, separators=(",", ":"), ensure_ascii=False)

    @Slot(int, result=str)
    def list_learning_sessions(self, limit):
        try:
            sessions = self._learning_service.list_sessions(limit=limit)
        except ValueError as error:
            qWarning(f"Could not list P.O.L.A.R.I.S study sessions: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not list P.O.L.A.R.I.S study sessions: {error}")
            self.operationFailed.emit("Study sessions could not be loaded locally.")
            return ""
        return json.dumps(sessions, separators=(",", ":"), ensure_ascii=False)

    @Slot(result=str)
    def get_learning_summary(self):
        try:
            summary = self._learning_service.get_learning_summary()
        except (ValueError, sqlite3.Error) as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S learning summary: {error}")
            self.operationFailed.emit("Learning totals could not be loaded locally.")
            return ""
        return json.dumps(summary, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, str, str, str, result=str)
    def start_learning_session(self, subject_id, course_id, goal_id, notes):
        try:
            session_id = self._learning_service.start_session(
                subject_id=subject_id or None,
                course_id=course_id or None,
                learning_goal_id=goal_id or None,
                notes=notes,
            )
        except ValueError as error:
            qWarning(f"Could not start P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not start P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit("The study session could not be started locally.")
            return ""
        self.learningChanged.emit()
        return session_id

    @Slot(int, str, str, str, str, str, result=str)
    def log_learning_session(
        self, duration_minutes, subject_id, course_id, goal_id, notes, reflection
    ):
        try:
            session_id = self._learning_service.log_session(
                duration_minutes,
                subject_id=subject_id or None,
                course_id=course_id or None,
                learning_goal_id=goal_id or None,
                notes=notes,
                reflection=reflection,
            )
        except ValueError as error:
            qWarning(f"Could not log P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not log P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit("The study session could not be logged locally.")
            return ""
        self.learningChanged.emit()
        return session_id

    @Slot(str, result=bool)
    def pause_learning_session(self, session_id):
        return self._change_learning_session(
            session_id, self._learning_service.pause_session, "pause"
        )

    @Slot(str, result=bool)
    def resume_learning_session(self, session_id):
        return self._change_learning_session(
            session_id, self._learning_service.resume_session, "resume"
        )

    @Slot(str, result=bool)
    def start_learning_break(self, session_id):
        return self._change_learning_session(
            session_id, self._learning_service.start_break, "start a break"
        )

    @Slot(str, result=bool)
    def end_learning_break(self, session_id):
        return self._change_learning_session(
            session_id, self._learning_service.end_break, "end a break"
        )

    @Slot(str, result=bool)
    def stop_learning_session(self, session_id):
        return self._change_learning_session(
            session_id, self._learning_service.stop_session, "stop"
        )

    def _change_learning_session(self, session_id, operation, action):
        try:
            operation(session_id)
        except ValueError as error:
            qWarning(f"Could not {action} the P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not {action} the P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit("The study session could not be updated locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, str, str, result=bool)
    def update_learning_session(self, session_id, notes, reflection):
        try:
            self._learning_service.update_session(session_id, notes, reflection)
        except ValueError as error:
            qWarning(f"Could not update P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not update P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit("The study session could not be updated locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, str, str, int, result=bool)
    def update_manual_learning_session(
        self, session_id, notes, reflection, duration_minutes
    ):
        try:
            self._learning_service.update_session(
                session_id, notes, reflection, duration_minutes
            )
        except ValueError as error:
            qWarning(f"Could not edit P.O.L.A.R.I.S manual study log: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not edit P.O.L.A.R.I.S manual study log: {error}")
            self.operationFailed.emit("The manual study log could not be updated.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, result=bool)
    def delete_learning_session(self, session_id):
        try:
            self._learning_service.delete_session(session_id)
        except ValueError as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S study session: {error}")
            self.operationFailed.emit("The study session could not be deleted locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, result=str)
    def list_learning_session_history(self, session_id):
        try:
            history = self._learning_service.list_session_history(session_id)
        except ValueError as error:
            qWarning(f"Could not list P.O.L.A.R.I.S study-session history: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not list P.O.L.A.R.I.S study-session history: {error}")
            self.operationFailed.emit("Study-session history could not be loaded.")
            return ""
        return json.dumps(history, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, str, result=str)
    def create_learning_subject(self, name, description):
        try:
            subject_id = self._learning_service.create_subject(name, description)
        except ValueError as error:
            qWarning(f"Could not create P.O.L.A.R.I.S learning subject: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not create P.O.L.A.R.I.S learning subject: {error}")
            self.operationFailed.emit("The subject could not be saved locally.")
            return ""
        self.learningChanged.emit()
        return subject_id

    @Slot(str, str, str, result=bool)
    def update_learning_subject(self, subject_id, name, description):
        try:
            self._learning_service.update_subject(subject_id, name, description)
        except ValueError as error:
            qWarning(f"Could not update P.O.L.A.R.I.S learning subject: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not update P.O.L.A.R.I.S learning subject: {error}")
            self.operationFailed.emit("The subject could not be updated locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, bool, result=bool)
    def set_learning_subject_archived(self, subject_id, archived):
        try:
            self._learning_service.set_subject_archived(subject_id, archived)
        except ValueError as error:
            qWarning(f"Could not change P.O.L.A.R.I.S subject status: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not change P.O.L.A.R.I.S subject status: {error}")
            self.operationFailed.emit("The subject status could not be saved locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, result=bool)
    def delete_learning_subject(self, subject_id):
        try:
            self._learning_service.delete_subject(subject_id)
        except ValueError as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S learning subject: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S learning subject: {error}")
            self.operationFailed.emit("The subject could not be deleted locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, str, str, str, result=str)
    def create_course(self, subject_id, title, description, resource_url):
        try:
            course_id = self._learning_service.create_course(
                subject_id, title, description, resource_url
            )
        except ValueError as error:
            qWarning(f"Could not create P.O.L.A.R.I.S course: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not create P.O.L.A.R.I.S course: {error}")
            self.operationFailed.emit("The course could not be saved locally.")
            return ""
        self.learningChanged.emit()
        return course_id

    @Slot(str, str, str, str, str, str, int, result=bool)
    def update_course(
        self,
        course_id,
        subject_id,
        title,
        description,
        resource_url,
        status,
        progress_percent,
    ):
        try:
            self._learning_service.update_course(
                course_id,
                subject_id,
                title,
                description,
                resource_url,
                status,
                progress_percent,
            )
        except ValueError as error:
            qWarning(f"Could not update P.O.L.A.R.I.S course: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not update P.O.L.A.R.I.S course: {error}")
            self.operationFailed.emit("The course could not be updated locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, str, result=bool)
    def set_course_status(self, course_id, status):
        try:
            self._learning_service.set_course_status(course_id, status)
        except ValueError as error:
            qWarning(f"Could not change P.O.L.A.R.I.S course status: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not change P.O.L.A.R.I.S course status: {error}")
            self.operationFailed.emit("The course status could not be saved locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, result=bool)
    def delete_course(self, course_id):
        try:
            self._learning_service.delete_course(course_id)
        except ValueError as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S course: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not delete P.O.L.A.R.I.S course: {error}")
            self.operationFailed.emit("The course could not be deleted locally.")
            return False
        self.learningChanged.emit()
        return True

    @Slot(str, result=str)
    def get_activity(self, activity_id):
        try:
            activity = self._activity_service.get_activity(activity_id)
        except ValueError as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(str(error))
            return ""
        return json.dumps(activity, separators=(",", ":"), ensure_ascii=False)

    @Slot(str, result=str)
    def create_activity(self, serialized_activity):
        try:
            payload = self._parse_activity_payload(serialized_activity)
            activity_id = self._activity_service.create_activity(payload)
        except json.JSONDecodeError:
            message = "Activity data is invalid."
            qWarning(message)
            self.operationFailed.emit(message)
            return ""
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not create P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit("The activity could not be saved locally.")
            return ""
        self.activitiesChanged.emit()
        return activity_id

    @Slot(str, str, result=bool)
    def update_activity(self, activity_id, serialized_activity):
        try:
            payload = self._parse_activity_payload(serialized_activity)
            self._activity_service.update_activity(activity_id, payload)
        except json.JSONDecodeError:
            message = "Activity data is invalid."
            qWarning(message)
            self.operationFailed.emit(message)
            return False
        except ValueError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S activity update: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not update P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit("The activity could not be updated locally.")
            return False
        self.activitiesChanged.emit()
        return True

    @Slot(str, result=bool)
    def start_activity_timer(self, activity_id):
        try:
            self._activity_service.start_activity_timer(activity_id)
        except ValueError as error:
            qWarning(f"Could not start P.O.L.A.R.I.S activity timer: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not start P.O.L.A.R.I.S activity timer: {error}")
            self.operationFailed.emit("The activity timer could not be started locally.")
            return False
        self.activitiesChanged.emit()
        return True

    @Slot(str, result=bool)
    def stop_activity_timer(self, activity_id):
        try:
            self._activity_service.stop_activity_timer(activity_id)
        except ValueError as error:
            qWarning(f"Could not stop P.O.L.A.R.I.S activity timer: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not stop P.O.L.A.R.I.S activity timer: {error}")
            self.operationFailed.emit("The activity timer could not be stopped locally.")
            return False
        self.activitiesChanged.emit()
        return True

    @Slot(result=str)
    def get_active_activity_timer(self):
        try:
            timer = self._activity_service.get_active_activity_timer()
        except sqlite3.Error as error:
            qWarning(f"Could not retrieve P.O.L.A.R.I.S activity timer: {error}")
            self.operationFailed.emit("The active timer could not be loaded locally.")
            return ""
        return json.dumps(timer, separators=(",", ":"))

    @Slot(str, result=bool)
    def complete_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.complete_activity(activity_id),
            "complete",
        )

    @Slot(str, result=bool)
    def reopen_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.reopen_activity(activity_id),
            "reopen",
        )

    @Slot(str, result=bool)
    def archive_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.archive_activity(activity_id),
            "archive",
        )

    @Slot(str, result=bool)
    def restore_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.restore_activity(activity_id),
            "restore",
        )

    @Slot(str, result=bool)
    def delete_activity(self, activity_id):
        return self._run_activity_action(
            lambda: self._activity_service.delete_activity(activity_id),
            "delete",
        )

    @Slot(str, result=str)
    def duplicate_activity(self, activity_id):
        try:
            duplicate_id = self._activity_service.duplicate_activity(activity_id)
        except ValueError as error:
            qWarning(f"Could not duplicate P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(str(error))
            return ""
        except sqlite3.Error as error:
            qWarning(f"Could not duplicate P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit("The activity could not be duplicated locally.")
            return ""
        self.activitiesChanged.emit()
        return duplicate_id

    def _parse_activity_payload(self, serialized_activity):
        payload = json.loads(serialized_activity)
        if not isinstance(payload, dict):
            raise ValueError("Activity data must be an object.")
        for field, label in (
            ("starts_at", "Start date and time"),
            ("due_at", "Due date and time"),
        ):
            local_field = f"{field}_local"
            utc_field = f"{field}_utc"
            if utc_field in payload:
                raise ValueError(
                    f"{label} must be entered as a local date and time."
                )
            value = payload.pop(local_field, None)
            payload[utc_field] = self._normalize_activity_datetime(value, label)
        return payload

    def _normalize_activity_datetime(self, value, field_name):
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be text.")
        normalized = value.strip()
        if not normalized:
            return None
        parsed = self._parse_formatted_activity_datetime(normalized)
        if parsed is None:
            example = self.get_activity_datetime_example()
            raise ValueError(f"{field_name} must match this format: {example}.")
        date, time = parsed
        time_zone = self._activity_time_zone()
        local_datetime = QDateTime(
            date,
            time,
            time_zone,
            QDateTime.TransitionResolution.Reject,
        )
        if not local_datetime.isValid():
            raise ValueError(
                f"{field_name} is ambiguous or invalid in "
                f"{time_zone.id().toStdString()}. Choose another local time."
            )
        return local_datetime.toUTC().toString(Qt.DateFormat.ISODateWithMs)

    def _run_activity_action(self, action, name):
        try:
            action()
        except ValueError as error:
            qWarning(f"Could not {name} P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(str(error))
            return False
        except sqlite3.Error as error:
            qWarning(f"Could not {name} P.O.L.A.R.I.S activity: {error}")
            self.operationFailed.emit(f"The activity could not be {name}d locally.")
            return False
        self.activitiesChanged.emit()
        return True

    @Slot(str, result=str)
    def load_collection(self, name):
        if name not in self.COLLECTIONS:
            qWarning(f"Unknown P.O.L.A.R.I.S collection: {name}")
            return "null"

        row = self._connection.execute(
            "SELECT value FROM collections WHERE name = ?", (name,)
        ).fetchone()
        return row[0] if row else "null"

    @Slot(str, str, result=bool)
    def save_collection(self, name, serialized_value):
        if name not in self.COLLECTIONS:
            qWarning(f"Unknown P.O.L.A.R.I.S collection: {name}")
            return False

        try:
            value = json.loads(serialized_value)
        except json.JSONDecodeError as error:
            qWarning(f"Invalid P.O.L.A.R.I.S collection data: {error}")
            return False

        if not isinstance(value, list):
            qWarning(f"Invalid data type for P.O.L.A.R.I.S collection: {name}")
            return False

        compact_value = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
        try:
            with self._connection:
                self._connection.execute(
                    """
                    INSERT INTO collections (name, value)
                    VALUES (?, ?)
                    ON CONFLICT(name) DO UPDATE SET value = excluded.value
                    """,
                    (name, compact_value),
                )
        except sqlite3.Error as error:
            qWarning(f"Could not save P.O.L.A.R.I.S local data: {error}")
            return False

        return True

    @Slot()
    def close(self):
        self._database.close()

    @Slot()
    def initialize_system(self):
        print("P.O.L.A.R.I.S system initialized.")

    def _current_user_datetime(self):
        profile = self._profile_service.get_profile()
        time_zone = (
            profile["time_zone"]
            if profile is not None
            else self.get_local_time_zone()
        )
        return QDateTime.currentDateTime().toTimeZone(
            QTimeZone(time_zone.encode("utf-8"))
        )

    @Slot(result=str)
    def get_greeting(self):
        current_hour = self._current_user_datetime().time().hour()
        if current_hour < 12:
            return "Good Morning"
        if current_hour < 17:
            return "Good Afternoon"
        return "Good Evening"

    @Slot(result=str)
    def get_current_date(self):
        settings = self._settings_service.get_settings()
        date_format_key = settings["date_format"]
        if not isinstance(date_format_key, str):
            raise ValueError("The saved date format is invalid.")
        date_format = DATE_FORMATS[date_format_key]
        return self._current_user_datetime().toString(date_format)

    @Slot(result=str)
    def get_current_time(self):
        settings = self._settings_service.get_settings()
        time_format = "h:mm AP" if settings["time_format"] == "12-hour" else "HH:mm"
        return self._current_user_datetime().toString(time_format)


system_controller = SystemController()
