import sqlite3
import uuid
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit

from database import Database


_COURSE_STATUSES = {"not_started", "in_progress", "completed", "paused", "archived"}
_GOAL_STATUSES = {"active", "completed", "paused", "archived"}
_PRIORITIES = {"low", "normal", "high", "urgent"}


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


class LearningRecordNotFoundError(ValueError):
    pass


class LearningService:
    def __init__(self, database: Database) -> None:
        self._database = database

    def list_subjects(
        self, *, include_archived: bool = True
    ) -> list[dict[str, object]]:
        if type(include_archived) is not bool:
            raise ValueError("The archived-subject filter must be true or false.")
        rows = self._database.connection.execute(
            """
            SELECT s.id, s.name, s.description, s.status, s.created_at,
                   s.updated_at, s.archived_at, COUNT(c.id) AS course_count
            FROM learning_subjects s
            LEFT JOIN courses c ON c.subject_id = s.id
            WHERE ? = 1 OR s.status = 'active'
            GROUP BY s.id
            ORDER BY CASE s.status WHEN 'active' THEN 0 ELSE 1 END,
                     s.name COLLATE NOCASE
            """,
            (int(include_archived),),
        )
        return [dict(row) for row in rows]

    def create_subject(self, name: str, description: str = "") -> str:
        normalized_name = self._normalize_text(name, "Subject name", 120)
        if not normalized_name:
            raise ValueError("Enter a subject name.")
        normalized_description = self._normalize_text(
            description, "Subject description", 4000
        )
        subject_id = str(uuid.uuid4())
        now = _utc_now()
        with self._database.transaction() as connection:
            if connection.execute(
                """
                SELECT 1 FROM learning_subjects
                WHERE name COLLATE NOCASE = ?
                """,
                (normalized_name,),
            ).fetchone():
                raise ValueError("A subject with that name already exists.")
            connection.execute(
                """
                INSERT INTO learning_subjects (
                    id, name, description, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (subject_id, normalized_name, normalized_description, now, now),
            )
            self._record_history(
                connection, "subject", subject_id, "created", now, normalized_name
            )
        return subject_id

    def update_subject(
        self, subject_id: str, name: str, description: str = ""
    ) -> None:
        normalized_id = self._validate_id(subject_id, "Subject")
        normalized_name = self._normalize_text(name, "Subject name", 120)
        if not normalized_name:
            raise ValueError("Enter a subject name.")
        normalized_description = self._normalize_text(
            description, "Subject description", 4000
        )
        now = _utc_now()
        with self._database.transaction() as connection:
            row = connection.execute(
                "SELECT name, description FROM learning_subjects WHERE id = ?",
                (normalized_id,),
            ).fetchone()
            if row is None:
                raise LearningRecordNotFoundError("That subject no longer exists.")
            if (
                row["name"] == normalized_name
                and row["description"] == normalized_description
            ):
                return
            duplicate = connection.execute(
                """
                SELECT 1 FROM learning_subjects
                WHERE name COLLATE NOCASE = ? AND id != ?
                """,
                (normalized_name, normalized_id),
            ).fetchone()
            if duplicate is not None:
                raise ValueError("A subject with that name already exists.")
            connection.execute(
                """
                UPDATE learning_subjects
                SET name = ?, description = ?, updated_at = ?
                WHERE id = ?
                """,
                (normalized_name, normalized_description, now, normalized_id),
            )
            self._record_history(
                connection, "subject", normalized_id, "updated", now, normalized_name
            )

    def set_subject_archived(self, subject_id: str, archived: bool) -> None:
        normalized_id = self._validate_id(subject_id, "Subject")
        if type(archived) is not bool:
            raise ValueError("Subject archive state must be true or false.")
        status = "archived" if archived else "active"
        action = "archived" if archived else "restored"
        now = _utc_now()
        with self._database.transaction() as connection:
            row = connection.execute(
                "SELECT name, status FROM learning_subjects WHERE id = ?",
                (normalized_id,),
            ).fetchone()
            if row is None:
                raise LearningRecordNotFoundError("That subject no longer exists.")
            if row["status"] == status:
                return
            connection.execute(
                """
                UPDATE learning_subjects
                SET status = ?, archived_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, now if archived else None, now, normalized_id),
            )
            self._record_history(
                connection, "subject", normalized_id, action, now, row["name"]
            )

    def delete_subject(self, subject_id: str) -> None:
        normalized_id = self._validate_id(subject_id, "Subject")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = connection.execute(
                "SELECT name FROM learning_subjects WHERE id = ?",
                (normalized_id,),
            ).fetchone()
            if row is None:
                raise LearningRecordNotFoundError("That subject no longer exists.")
            linked_record = connection.execute(
                """
                SELECT 1 FROM courses WHERE subject_id = ?
                UNION ALL
                SELECT 1 FROM learning_goals WHERE subject_id = ?
                UNION ALL
                SELECT 1 FROM learning_sessions WHERE subject_id = ?
                LIMIT 1
                """,
                (normalized_id, normalized_id, normalized_id),
            ).fetchone()
            if linked_record is not None:
                raise ValueError(
                    "Archive this subject while it still has linked learning records."
                )
            self._record_history(
                connection, "subject", normalized_id, "deleted", now, row["name"]
            )
            connection.execute(
                "DELETE FROM learning_subjects WHERE id = ?", (normalized_id,)
            )

    def list_courses(self) -> list[dict[str, object]]:
        rows = self._database.connection.execute(
            """
            SELECT c.id, c.subject_id, s.name AS subject_name, c.title,
                   c.description, c.resource_url, c.status, c.priority,
                   c.target_date, c.progress_percent, c.created_at,
                   c.updated_at, c.completed_at, c.archived_at
            FROM courses c
            JOIN learning_subjects s ON s.id = c.subject_id
            ORDER BY CASE c.status
                         WHEN 'in_progress' THEN 0
                         WHEN 'not_started' THEN 1
                         WHEN 'paused' THEN 2
                         WHEN 'completed' THEN 3
                         ELSE 4
                     END,
                     s.name COLLATE NOCASE, c.title COLLATE NOCASE
            """
        )
        return [dict(row) for row in rows]

    def create_course(
        self,
        subject_id: str,
        title: str,
        description: str = "",
        resource_url: str = "",
    ) -> str:
        normalized_subject_id = self._validate_id(subject_id, "Subject")
        draft = self._validate_course_text(title, description, resource_url)
        course_id = str(uuid.uuid4())
        now = _utc_now()
        with self._database.transaction() as connection:
            self._require_active_subject(connection, normalized_subject_id)
            connection.execute(
                """
                INSERT INTO courses (
                    id, subject_id, title, description, resource_url,
                    status, priority, progress_percent, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'not_started', 'normal', 0, ?, ?)
                """,
                (
                    course_id,
                    normalized_subject_id,
                    draft["title"],
                    draft["description"],
                    draft["resource_url"],
                    now,
                    now,
                ),
            )
            self._record_history(
                connection, "course", course_id, "created", now, draft["title"]
            )
        return course_id

    def update_course(
        self,
        course_id: str,
        subject_id: str,
        title: str,
        description: str,
        resource_url: str,
        status: str,
        progress_percent: int,
    ) -> None:
        normalized_id = self._validate_id(course_id, "Course")
        normalized_subject_id = self._validate_id(subject_id, "Subject")
        draft = self._validate_course_text(title, description, resource_url)
        if not isinstance(status, str) or status not in _COURSE_STATUSES:
            raise ValueError("Choose a supported course status.")
        if type(progress_percent) is not int or not 0 <= progress_percent <= 100:
            raise ValueError("Course progress must be a whole number from 0 to 100.")
        progress = 100 if status == "completed" else progress_percent
        now = _utc_now()
        with self._database.transaction() as connection:
            self._require_active_subject(connection, normalized_subject_id)
            existing = connection.execute(
                "SELECT id FROM courses WHERE id = ?", (normalized_id,)
            ).fetchone()
            if existing is None:
                raise LearningRecordNotFoundError("That course no longer exists.")
            connection.execute(
                """
                UPDATE courses
                SET subject_id = ?, title = ?, description = ?, resource_url = ?,
                    status = ?, progress_percent = ?,
                    completed_at = CASE WHEN ? = 'completed' THEN
                        COALESCE(completed_at, ?) ELSE NULL END,
                    archived_at = CASE WHEN ? = 'archived' THEN
                        COALESCE(archived_at, ?) ELSE NULL END,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    normalized_subject_id,
                    draft["title"],
                    draft["description"],
                    draft["resource_url"],
                    status,
                    progress,
                    status,
                    now,
                    status,
                    now,
                    now,
                    normalized_id,
                ),
            )
            self._record_history(
                connection, "course", normalized_id, "updated", now, draft["title"]
            )

    def set_course_status(self, course_id: str, status: str) -> None:
        normalized_id = self._validate_id(course_id, "Course")
        if not isinstance(status, str) or status not in _COURSE_STATUSES:
            raise ValueError("Choose a supported course status.")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = connection.execute(
                "SELECT title, status, progress_percent FROM courses WHERE id = ?",
                (normalized_id,),
            ).fetchone()
            if row is None:
                raise LearningRecordNotFoundError("That course no longer exists.")
            if row["status"] == status:
                return
            progress = 100 if status == "completed" else row["progress_percent"]
            connection.execute(
                """
                UPDATE courses
                SET status = ?, progress_percent = ?,
                    completed_at = CASE WHEN ? = 'completed' THEN ? ELSE NULL END,
                    archived_at = CASE WHEN ? = 'archived' THEN ? ELSE NULL END,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    progress,
                    status,
                    now,
                    status,
                    now,
                    now,
                    normalized_id,
                ),
            )
            action = "completed" if status == "completed" else "updated"
            self._record_history(
                connection, "course", normalized_id, action, now, row["title"]
            )

    def delete_course(self, course_id: str) -> None:
        normalized_id = self._validate_id(course_id, "Course")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = connection.execute(
                "SELECT title FROM courses WHERE id = ?", (normalized_id,)
            ).fetchone()
            if row is None:
                raise LearningRecordNotFoundError("That course no longer exists.")
            linked_record = connection.execute(
                """
                SELECT 1 FROM learning_sessions WHERE course_id = ?
                UNION ALL
                SELECT 1 FROM learning_modules WHERE course_id = ?
                UNION ALL
                SELECT 1 FROM learning_goals WHERE course_id = ?
                LIMIT 1
                """,
                (normalized_id, normalized_id, normalized_id),
            ).fetchone()
            if linked_record is not None:
                raise ValueError(
                    "Archive this course while it still has lessons, goals, or "
                    "study sessions."
                )
            self._record_history(
                connection, "course", normalized_id, "deleted", now, row["title"]
            )
            connection.execute("DELETE FROM courses WHERE id = ?", (normalized_id,))

    def list_goals(self, *, include_archived: bool = False) -> list[dict[str, object]]:
        if type(include_archived) is not bool:
            raise ValueError("The archived-goal filter must be true or false.")
        rows = self._database.connection.execute(
            """
            SELECT g.id, g.subject_id, s.name AS subject_name,
                   g.course_id, c.title AS course_title, g.title,
                   g.description, g.status, g.priority, g.target_date,
                   g.progress_percent, g.created_at, g.updated_at,
                   g.completed_at, g.archived_at
            FROM learning_goals g
            LEFT JOIN learning_subjects s ON s.id = g.subject_id
            LEFT JOIN courses c ON c.id = g.course_id
            WHERE ? = 1 OR g.status != 'archived'
            ORDER BY CASE g.status
                         WHEN 'active' THEN 0
                         WHEN 'paused' THEN 1
                         WHEN 'completed' THEN 2
                         ELSE 3
                     END,
                     g.target_date IS NULL, g.target_date,
                     g.title COLLATE NOCASE
            """,
            (int(include_archived),),
        )
        return [dict(row) for row in rows]

    def create_goal(
        self,
        title: str,
        description: str = "",
        *,
        subject_id: str | None = None,
        course_id: str | None = None,
        priority: str = "normal",
        target_date: str | None = None,
    ) -> str:
        normalized_title = self._normalize_text(title, "Goal title", 200)
        if not normalized_title:
            raise ValueError("Enter a learning goal.")
        normalized_description = self._normalize_text(
            description, "Goal description", 4000
        )
        normalized_priority = self._validate_priority(priority)
        normalized_target_date = self._validate_target_date(target_date)
        subject_id, course_id = self._normalize_learning_links(
            subject_id, course_id
        )
        goal_id = str(uuid.uuid4())
        now = _utc_now()
        with self._database.transaction() as connection:
            subject_id, course_id, _ = self._resolve_learning_links(
                connection, subject_id, course_id, None
            )
            connection.execute(
                """
                INSERT INTO learning_goals (
                    id, subject_id, course_id, title, description, status,
                    priority, target_date, progress_percent, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'active', ?, ?, 0, ?, ?)
                """,
                (
                    goal_id,
                    subject_id,
                    course_id,
                    normalized_title,
                    normalized_description,
                    normalized_priority,
                    normalized_target_date,
                    now,
                    now,
                ),
            )
            self._record_history(
                connection, "learning_goal", goal_id, "created", now, normalized_title
            )
        return goal_id

    def update_goal(
        self,
        goal_id: str,
        title: str,
        description: str,
        subject_id: str | None,
        course_id: str | None,
        priority: str,
        target_date: str | None,
        status: str,
        progress_percent: int,
    ) -> None:
        normalized_id = self._validate_id(goal_id, "Learning goal")
        normalized_title = self._normalize_text(title, "Goal title", 200)
        if not normalized_title:
            raise ValueError("Enter a learning goal.")
        normalized_description = self._normalize_text(
            description, "Goal description", 4000
        )
        normalized_priority = self._validate_priority(priority)
        normalized_target_date = self._validate_target_date(target_date)
        if not isinstance(status, str) or status not in _GOAL_STATUSES:
            raise ValueError("Choose a supported learning-goal status.")
        if type(progress_percent) is not int or not 0 <= progress_percent <= 100:
            raise ValueError("Goal progress must be a whole number from 0 to 100.")
        progress = 100 if status == "completed" else progress_percent
        subject_id, course_id = self._normalize_learning_links(
            subject_id, course_id
        )
        now = _utc_now()
        with self._database.transaction() as connection:
            subject_id, course_id, _ = self._resolve_learning_links(
                connection, subject_id, course_id, None
            )
            existing = connection.execute(
                "SELECT id, title FROM learning_goals WHERE id = ?",
                (normalized_id,),
            ).fetchone()
            if existing is None:
                raise LearningRecordNotFoundError("That learning goal no longer exists.")
            connection.execute(
                """
                UPDATE learning_goals
                SET subject_id = ?, course_id = ?, title = ?, description = ?,
                    status = ?, priority = ?, target_date = ?,
                    progress_percent = ?,
                    completed_at = CASE WHEN ? = 'completed' THEN
                        COALESCE(completed_at, ?) ELSE NULL END,
                    archived_at = CASE WHEN ? = 'archived' THEN
                        COALESCE(archived_at, ?) ELSE NULL END,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    subject_id,
                    course_id,
                    normalized_title,
                    normalized_description,
                    status,
                    normalized_priority,
                    normalized_target_date,
                    progress,
                    status,
                    now,
                    status,
                    now,
                    now,
                    normalized_id,
                ),
            )
            self._record_history(
                connection, "learning_goal", normalized_id, "updated", now, normalized_title
            )

    def set_goal_progress(self, goal_id: str, progress_percent: int) -> None:
        normalized_id = self._validate_id(goal_id, "Learning goal")
        if type(progress_percent) is not int or not 0 <= progress_percent <= 100:
            raise ValueError("Goal progress must be a whole number from 0 to 100.")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = connection.execute(
                "SELECT title, status, progress_percent FROM learning_goals WHERE id = ?",
                (normalized_id,),
            ).fetchone()
            if row is None:
                raise LearningRecordNotFoundError("That learning goal no longer exists.")
            if row["status"] == "archived":
                raise ValueError("Restore the learning goal before changing its progress.")
            status = "completed" if progress_percent == 100 else row["status"]
            if status == "completed" and progress_percent < 100:
                status = "active"
            if (
                row["progress_percent"] == progress_percent
                and row["status"] == status
            ):
                return
            connection.execute(
                """
                UPDATE learning_goals
                SET progress_percent = ?, status = ?,
                    completed_at = CASE WHEN ? = 'completed' THEN ? ELSE NULL END,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    progress_percent,
                    status,
                    status,
                    now,
                    now,
                    normalized_id,
                ),
            )
            self._record_history(
                connection,
                "learning_goal",
                normalized_id,
                "completed" if status == "completed" else "progress_updated",
                now,
                row["title"],
            )

    def set_goal_status(self, goal_id: str, status: str) -> None:
        normalized_id = self._validate_id(goal_id, "Learning goal")
        if not isinstance(status, str) or status not in _GOAL_STATUSES:
            raise ValueError("Choose a supported learning-goal status.")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = connection.execute(
                "SELECT title, status, progress_percent FROM learning_goals WHERE id = ?",
                (normalized_id,),
            ).fetchone()
            if row is None:
                raise LearningRecordNotFoundError("That learning goal no longer exists.")
            if row["status"] == status:
                return
            progress = 100 if status == "completed" else row["progress_percent"]
            connection.execute(
                """
                UPDATE learning_goals
                SET status = ?, progress_percent = ?,
                    completed_at = CASE WHEN ? = 'completed' THEN ? ELSE NULL END,
                    archived_at = CASE WHEN ? = 'archived' THEN ? ELSE NULL END,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    progress,
                    status,
                    now,
                    status,
                    now,
                    now,
                    normalized_id,
                ),
            )
            self._record_history(
                connection,
                "learning_goal",
                normalized_id,
                "completed" if status == "completed" else "updated",
                now,
                row["title"],
            )

    def delete_goal(self, goal_id: str) -> None:
        normalized_id = self._validate_id(goal_id, "Learning goal")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = connection.execute(
                "SELECT title FROM learning_goals WHERE id = ?", (normalized_id,)
            ).fetchone()
            if row is None:
                raise LearningRecordNotFoundError("That learning goal no longer exists.")
            linked_session = connection.execute(
                "SELECT 1 FROM learning_sessions WHERE learning_goal_id = ? LIMIT 1",
                (normalized_id,),
            ).fetchone()
            if linked_session is not None:
                raise ValueError(
                    "Archive this goal while it is linked to study-session history."
                )
            self._record_history(
                connection, "learning_goal", normalized_id, "deleted", now, row["title"]
            )
            connection.execute(
                "DELETE FROM learning_goals WHERE id = ?", (normalized_id,)
            )

    def start_session(
        self,
        *,
        subject_id: str | None = None,
        course_id: str | None = None,
        learning_goal_id: str | None = None,
        notes: str = "",
    ) -> str:
        subject_id, course_id = self._normalize_learning_links(
            subject_id, course_id
        )
        normalized_goal_id = self._normalize_optional_id(
            learning_goal_id, "Learning goal"
        )
        normalized_notes = self._normalize_text(notes, "Session notes", 4000)
        now = _utc_now()
        session_id = str(uuid.uuid4())
        with self._database.transaction() as connection:
            if connection.execute(
                "SELECT 1 FROM learning_sessions WHERE status = 'running' LIMIT 1"
            ).fetchone():
                raise ValueError("Stop or pause the running study session first.")
            subject_id, course_id, normalized_goal_id = self._resolve_learning_links(
                connection, subject_id, course_id, normalized_goal_id
            )
            connection.execute(
                """
                INSERT INTO learning_sessions (
                    id, subject_id, course_id, learning_goal_id, status,
                    started_at_utc, elapsed_seconds, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'running', ?, 0, ?, ?, ?)
                """,
                (
                    session_id,
                    subject_id,
                    course_id,
                    normalized_goal_id,
                    now,
                    normalized_notes,
                    now,
                    now,
                ),
            )
            self._insert_open_segment(connection, session_id, "focus", now)
            self._record_history(
                connection, "learning_session", session_id, "started", now, ""
            )
        return session_id

    def get_active_session(self) -> dict[str, object] | None:
        row = self._session_query(
            """
            WHERE ls.status = 'running'
            LIMIT 1
            """
        ).fetchone()
        if row is None:
            return None
        return self._session_with_live_elapsed(row, _utc_now())

    def list_sessions(self, *, limit: int = 100) -> list[dict[str, object]]:
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("Study-session history limits must be between 1 and 500.")
        now = _utc_now()
        rows = self._session_query(
            """
            ORDER BY ls.started_at_utc DESC, ls.id
            LIMIT ?
            """,
            (limit,),
        )
        return [self._session_with_live_elapsed(row, now) for row in rows]

    def pause_session(self, session_id: str) -> None:
        normalized_id = self._validate_id(session_id, "Study session")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = self._require_session(connection, normalized_id)
            if row["status"] != "running":
                raise ValueError("Only a running study session can be paused.")
            segment_type, duration = self._close_open_segment(
                connection, normalized_id, now
            )
            elapsed = row["elapsed_seconds"] + (
                duration if segment_type == "focus" else 0
            )
            connection.execute(
                """
                UPDATE learning_sessions
                SET status = 'paused', elapsed_seconds = ?, updated_at = ?
                WHERE id = ?
                """,
                (elapsed, now, normalized_id),
            )
            self._record_history(
                connection,
                "learning_session",
                normalized_id,
                "paused",
                now,
                "",
            )

    def resume_session(self, session_id: str) -> None:
        normalized_id = self._validate_id(session_id, "Study session")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = self._require_session(connection, normalized_id)
            if row["status"] != "paused":
                raise ValueError("Only a paused study session can be resumed.")
            self._require_no_running_session(connection)
            connection.execute(
                """
                UPDATE learning_sessions
                SET status = 'running', updated_at = ?
                WHERE id = ?
                """,
                (now, normalized_id),
            )
            self._insert_open_segment(connection, normalized_id, "focus", now)
            self._record_history(
                connection,
                "learning_session",
                normalized_id,
                "resumed",
                now,
                "",
            )

    def start_break(self, session_id: str) -> None:
        normalized_id = self._validate_id(session_id, "Study session")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = self._require_session(connection, normalized_id)
            if row["status"] != "running":
                raise ValueError("A break can only start during a running session.")
            segment_type, duration = self._close_open_segment(
                connection, normalized_id, now
            )
            if segment_type != "focus":
                raise ValueError("This study session is already on a break.")
            connection.execute(
                """
                UPDATE learning_sessions
                SET elapsed_seconds = elapsed_seconds + ?, updated_at = ?
                WHERE id = ?
                """,
                (duration, now, normalized_id),
            )
            self._insert_open_segment(connection, normalized_id, "break", now)
            self._record_history(
                connection,
                "learning_session",
                normalized_id,
                "break_started",
                now,
                "",
            )

    def end_break(self, session_id: str) -> None:
        normalized_id = self._validate_id(session_id, "Study session")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = self._require_session(connection, normalized_id)
            if row["status"] != "running":
                raise ValueError("Only a running study session can end a break.")
            segment_type, _ = self._close_open_segment(
                connection, normalized_id, now
            )
            if segment_type != "break":
                raise ValueError("This study session is not on a break.")
            self._insert_open_segment(connection, normalized_id, "focus", now)
            self._record_history(
                connection,
                "learning_session",
                normalized_id,
                "break_ended",
                now,
                "",
            )

    def stop_session(self, session_id: str) -> None:
        normalized_id = self._validate_id(session_id, "Study session")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = self._require_session(connection, normalized_id)
            if row["status"] == "stopped":
                raise ValueError("This study session has already been stopped.")
            elapsed = row["elapsed_seconds"]
            if row["status"] == "running":
                segment_type, duration = self._close_open_segment(
                    connection, normalized_id, now
                )
                if segment_type == "focus":
                    elapsed += duration
            connection.execute(
                """
                UPDATE learning_sessions
                SET status = 'stopped', elapsed_seconds = ?,
                    ended_at_utc = ?, updated_at = ?
                WHERE id = ?
                """,
                (elapsed, now, now, normalized_id),
            )
            self._record_history(
                connection,
                "learning_session",
                normalized_id,
                "stopped",
                now,
                "",
            )

    def log_session(
        self,
        duration_minutes: int,
        *,
        subject_id: str | None = None,
        course_id: str | None = None,
        learning_goal_id: str | None = None,
        notes: str = "",
        reflection: str = "",
    ) -> str:
        if type(duration_minutes) is not int or not 1 <= duration_minutes <= 1440:
            raise ValueError("Manual study time must be from 1 to 1440 minutes.")
        subject_id, course_id = self._normalize_learning_links(
            subject_id, course_id
        )
        normalized_goal_id = self._normalize_optional_id(
            learning_goal_id, "Learning goal"
        )
        normalized_notes = self._normalize_text(notes, "Session notes", 4000)
        normalized_reflection = self._normalize_text(
            reflection, "Session reflection", 4000
        )
        ended = self._parse_utc(_utc_now(), "Current time")
        seconds = duration_minutes * 60
        started = self._format_utc(ended - timedelta(seconds=seconds))
        ended_text = self._format_utc(ended)
        session_id = str(uuid.uuid4())
        with self._database.transaction() as connection:
            subject_id, course_id, normalized_goal_id = self._resolve_learning_links(
                connection, subject_id, course_id, normalized_goal_id
            )
            connection.execute(
                """
                INSERT INTO learning_sessions (
                    id, subject_id, course_id, learning_goal_id, status,
                    started_at_utc, ended_at_utc, elapsed_seconds, notes,
                    reflection, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'stopped', ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    subject_id,
                    course_id,
                    normalized_goal_id,
                    started,
                    ended_text,
                    seconds,
                    normalized_notes,
                    normalized_reflection,
                    ended_text,
                    ended_text,
                ),
            )
            self._insert_closed_segment(
                connection, session_id, "focus", started, ended_text, seconds
            )
            self._record_history(
                connection,
                "learning_session",
                session_id,
                "manual_log",
                ended_text,
                f"{duration_minutes} minutes",
            )
        return session_id

    def update_session(
        self,
        session_id: str,
        notes: str,
        reflection: str,
        duration_minutes: int | None = None,
    ) -> None:
        normalized_id = self._validate_id(session_id, "Study session")
        normalized_notes = self._normalize_text(notes, "Session notes", 4000)
        normalized_reflection = self._normalize_text(
            reflection, "Session reflection", 4000
        )
        if duration_minutes is not None and (
            type(duration_minutes) is not int or not 1 <= duration_minutes <= 1440
        ):
            raise ValueError("Manual study time must be from 1 to 1440 minutes.")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = self._require_session(connection, normalized_id)
            if row["status"] == "running":
                raise ValueError("Pause or stop a study session before editing it.")
            if duration_minutes is not None:
                manual_log = connection.execute(
                    """
                    SELECT 1 FROM record_history
                    WHERE record_type = 'learning_session'
                      AND record_id = ? AND action = 'manual_log'
                    LIMIT 1
                    """,
                    (normalized_id,),
                ).fetchone()
                if manual_log is None:
                    raise ValueError(
                        "Only manually logged study time can have its duration edited."
                    )
                segments = connection.execute(
                    """
                    SELECT id, segment_type, ended_at_utc
                    FROM learning_session_segments
                    WHERE session_id = ?
                    ORDER BY started_at_utc
                    """,
                    (normalized_id,),
                ).fetchall()
                if (
                    len(segments) != 1
                    or segments[0]["segment_type"] != "focus"
                    or segments[0]["ended_at_utc"] is None
                    or row["ended_at_utc"] is None
                ):
                    raise ValueError("The manual study log has invalid time segments.")
                seconds = duration_minutes * 60
                started = self._format_utc(
                    self._parse_utc(row["ended_at_utc"], "Session end")
                    - timedelta(seconds=seconds)
                )
                connection.execute(
                    """
                    UPDATE learning_session_segments
                    SET started_at_utc = ?, duration_seconds = ?
                    WHERE id = ?
                    """,
                    (started, seconds, segments[0]["id"]),
                )
                connection.execute(
                    """
                    UPDATE learning_sessions
                    SET started_at_utc = ?, elapsed_seconds = ?
                    WHERE id = ?
                    """,
                    (started, seconds, normalized_id),
                )
            if (
                row["notes"] == normalized_notes
                and row["reflection"] == normalized_reflection
                and duration_minutes is None
            ):
                return
            connection.execute(
                """
                UPDATE learning_sessions
                SET notes = ?, reflection = ?, updated_at = ?
                WHERE id = ?
                """,
                (normalized_notes, normalized_reflection, now, normalized_id),
            )
            self._record_history(
                connection,
                "learning_session",
                normalized_id,
                "updated",
                now,
                "",
            )

    def delete_session(self, session_id: str) -> None:
        normalized_id = self._validate_id(session_id, "Study session")
        now = _utc_now()
        with self._database.transaction() as connection:
            row = self._require_session(connection, normalized_id)
            if row["status"] == "running":
                raise ValueError("Stop the running study session before deleting it.")
            self._record_history(
                connection,
                "learning_session",
                normalized_id,
                "deleted",
                now,
                "",
            )
            connection.execute(
                "DELETE FROM learning_sessions WHERE id = ?", (normalized_id,)
            )

    def list_session_history(self, session_id: str) -> list[dict[str, object]]:
        normalized_id = self._validate_id(session_id, "Study session")
        self._require_session(self._database.connection, normalized_id)
        rows = self._database.connection.execute(
            """
            SELECT action, occurred_at, summary
            FROM record_history
            WHERE record_type = 'learning_session' AND record_id = ?
            ORDER BY occurred_at, id
            """,
            (normalized_id,),
        )
        return [dict(row) for row in rows]

    def get_learning_summary(self) -> dict[str, int]:
        now = _utc_now()
        current_time = self._parse_utc(now, "Current time")
        today = current_time.date()
        day_start = datetime.combine(today, datetime.min.time(), timezone.utc)
        week_start = day_start - timedelta(days=today.weekday())
        month_start = day_start.replace(day=1)
        year_start = day_start.replace(month=1, day=1)
        periods = {
            "today": (day_start, day_start + timedelta(days=1)),
            "week": (week_start, day_start + timedelta(days=1)),
            "month": (
                month_start,
                (month_start.replace(day=28) + timedelta(days=4)).replace(day=1),
            ),
            "year": (year_start, year_start.replace(year=year_start.year + 1)),
        }
        focus_totals = {"total": 0, "today": 0, "week": 0, "month": 0, "year": 0}
        segments = self._database.connection.execute(
            """
            SELECT started_at_utc, ended_at_utc
            FROM learning_session_segments
            WHERE segment_type = 'focus'
            """
        )
        for segment in segments:
            started = self._parse_utc(segment["started_at_utc"], "Focus start")
            ended = (
                self._parse_utc(segment["ended_at_utc"], "Focus end")
                if segment["ended_at_utc"] is not None
                else current_time
            )
            seconds = self._elapsed_seconds(
                self._format_utc(started), self._format_utc(ended)
            )
            focus_totals["total"] += seconds
            for name, (period_start, period_end) in periods.items():
                overlap_start = max(started, period_start)
                overlap_end = min(ended, period_end)
                if overlap_end > overlap_start:
                    focus_totals[name] += int(
                        (overlap_end - overlap_start).total_seconds()
                    )
        goal_rows = self._database.connection.execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed
            FROM learning_goals
            WHERE status != 'archived'
            """
        ).fetchone()
        course_rows = self._database.connection.execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed
            FROM courses
            WHERE status != 'archived'
            """
        ).fetchone()
        return {
            "total_focus_seconds": focus_totals["total"],
            "today_focus_seconds": focus_totals["today"],
            "week_focus_seconds": focus_totals["week"],
            "month_focus_seconds": focus_totals["month"],
            "year_focus_seconds": focus_totals["year"],
            "goal_count": int(goal_rows["total"] or 0),
            "completed_goal_count": int(goal_rows["completed"] or 0),
            "course_count": int(course_rows["total"] or 0),
            "completed_course_count": int(course_rows["completed"] or 0),
        }

    @staticmethod
    def _parse_utc(value: str, field_name: str) -> datetime:
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be a time-zone-aware ISO timestamp.")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError(
                f"{field_name} must be a time-zone-aware ISO timestamp."
            ) from error
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError(f"{field_name} must include a time-zone offset.")
        return parsed.astimezone(timezone.utc)

    @staticmethod
    def _format_utc(value: datetime) -> str:
        return value.astimezone(timezone.utc).isoformat(
            timespec="microseconds"
        ).replace("+00:00", "Z")

    @classmethod
    def _elapsed_seconds(cls, started_at_utc: str, ended_at_utc: str) -> int:
        started = cls._parse_utc(started_at_utc, "Start time")
        ended = cls._parse_utc(ended_at_utc, "End time")
        seconds = int((ended - started).total_seconds())
        if seconds < 0:
            raise ValueError("The system clock moved backwards during study time.")
        return seconds

    @staticmethod
    def _normalize_optional_id(value: str | None, entity: str) -> str | None:
        if value is None or value == "":
            return None
        return LearningService._validate_id(value, entity)

    @classmethod
    def _normalize_learning_links(
        cls, subject_id: str | None, course_id: str | None
    ) -> tuple[str | None, str | None]:
        return (
            cls._normalize_optional_id(subject_id, "Subject"),
            cls._normalize_optional_id(course_id, "Course"),
        )

    @staticmethod
    def _validate_priority(priority: str) -> str:
        if not isinstance(priority, str) or priority not in _PRIORITIES:
            raise ValueError("Choose a supported learning priority.")
        return priority

    @staticmethod
    def _validate_target_date(target_date: str | None) -> str | None:
        if target_date is None or target_date == "":
            return None
        if not isinstance(target_date, str):
            raise ValueError("Goal target date must use YYYY-MM-DD.")
        try:
            return date.fromisoformat(target_date).isoformat()
        except ValueError as error:
            raise ValueError("Goal target date must use YYYY-MM-DD.") from error

    @classmethod
    def _resolve_learning_links(
        cls,
        connection: sqlite3.Connection,
        subject_id: str | None,
        course_id: str | None,
        learning_goal_id: str | None,
    ) -> tuple[str | None, str | None, str | None]:
        goal_subject_id = None
        goal_course_id = None
        if learning_goal_id is not None:
            goal = connection.execute(
                """
                SELECT subject_id, course_id, status
                FROM learning_goals WHERE id = ?
                """,
                (learning_goal_id,),
            ).fetchone()
            if goal is None:
                raise LearningRecordNotFoundError("That learning goal no longer exists.")
            if goal["status"] == "archived":
                raise ValueError("Choose an active learning goal.")
            goal_subject_id = goal["subject_id"]
            goal_course_id = goal["course_id"]
            if course_id is not None and goal_course_id not in {None, course_id}:
                raise ValueError("The selected goal belongs to another course.")
            if subject_id is not None and goal_subject_id not in {None, subject_id}:
                raise ValueError("The selected goal belongs to another subject.")
            course_id = course_id or goal_course_id
            subject_id = subject_id or goal_subject_id

        if course_id is not None:
            course = connection.execute(
                """
                SELECT subject_id, status FROM courses WHERE id = ?
                """,
                (course_id,),
            ).fetchone()
            if course is None:
                raise LearningRecordNotFoundError("That course no longer exists.")
            if course["status"] == "archived":
                raise ValueError("Choose a course that is not archived.")
            if subject_id is not None and subject_id != course["subject_id"]:
                raise ValueError("The selected course belongs to another subject.")
            subject_id = course["subject_id"]

        if subject_id is not None:
            subject = connection.execute(
                "SELECT status FROM learning_subjects WHERE id = ?", (subject_id,)
            ).fetchone()
            if subject is None:
                raise LearningRecordNotFoundError("That subject no longer exists.")
            if subject["status"] != "active":
                raise ValueError("Choose an active subject.")
        return subject_id, course_id, learning_goal_id

    def _session_query(
        self, suffix: str, parameters: tuple[object, ...] = ()
    ) -> sqlite3.Cursor:
        return self._database.connection.execute(
            """
            SELECT ls.id, ls.subject_id, s.name AS subject_name,
                   ls.course_id, c.title AS course_title,
                   ls.learning_goal_id, g.title AS goal_title,
                   ls.status, ls.started_at_utc, ls.ended_at_utc,
                   ls.elapsed_seconds, ls.notes, ls.reflection,
                   ls.created_at, ls.updated_at,
                   EXISTS(
                       SELECT 1 FROM record_history h
                       WHERE h.record_type = 'learning_session'
                         AND h.record_id = ls.id AND h.action = 'manual_log'
                   ) AS is_manual_log
            FROM learning_sessions ls
            LEFT JOIN learning_subjects s ON s.id = ls.subject_id
            LEFT JOIN courses c ON c.id = ls.course_id
            LEFT JOIN learning_goals g ON g.id = ls.learning_goal_id
            """
            + suffix,
            parameters,
        )

    def _session_with_live_elapsed(
        self, row: sqlite3.Row, now: str
    ) -> dict[str, object]:
        session = dict(row)
        segment = self._database.connection.execute(
            """
            SELECT segment_type, started_at_utc
            FROM learning_session_segments
            WHERE session_id = ? AND ended_at_utc IS NULL
            LIMIT 1
            """,
            (session["id"],),
        ).fetchone()
        elapsed = int(session["elapsed_seconds"])
        if segment is not None and segment["segment_type"] == "focus":
            elapsed += self._elapsed_seconds(segment["started_at_utc"], now)
        session["elapsed_seconds"] = elapsed
        session["active_segment_type"] = (
            segment["segment_type"] if segment is not None else None
        )
        session["active_segment_started_at_utc"] = (
            segment["started_at_utc"] if segment is not None else None
        )
        return session

    @staticmethod
    def _require_session(
        connection: sqlite3.Connection, session_id: str
    ) -> sqlite3.Row:
        row = connection.execute(
            """
            SELECT id, status, started_at_utc, ended_at_utc,
                   elapsed_seconds, notes, reflection
            FROM learning_sessions WHERE id = ?
            """,
            (session_id,),
        ).fetchone()
        if row is None:
            raise LearningRecordNotFoundError("That study session no longer exists.")
        return row

    @staticmethod
    def _require_no_running_session(connection: sqlite3.Connection) -> None:
        if connection.execute(
            "SELECT 1 FROM learning_sessions WHERE status = 'running' LIMIT 1"
        ).fetchone():
            raise ValueError("Stop or pause the running study session first.")

    @staticmethod
    def _insert_open_segment(
        connection: sqlite3.Connection,
        session_id: str,
        segment_type: str,
        started_at_utc: str,
    ) -> None:
        connection.execute(
            """
            INSERT INTO learning_session_segments (
                id, session_id, segment_type, started_at_utc, duration_seconds
            ) VALUES (?, ?, ?, ?, 0)
            """,
            (str(uuid.uuid4()), session_id, segment_type, started_at_utc),
        )

    @staticmethod
    def _insert_closed_segment(
        connection: sqlite3.Connection,
        session_id: str,
        segment_type: str,
        started_at_utc: str,
        ended_at_utc: str,
        duration_seconds: int,
    ) -> None:
        connection.execute(
            """
            INSERT INTO learning_session_segments (
                id, session_id, segment_type, started_at_utc, ended_at_utc,
                duration_seconds
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                session_id,
                segment_type,
                started_at_utc,
                ended_at_utc,
                duration_seconds,
            ),
        )

    def _close_open_segment(
        self, connection: sqlite3.Connection, session_id: str, now: str
    ) -> tuple[str, int]:
        segment = connection.execute(
            """
            SELECT id, segment_type, started_at_utc
            FROM learning_session_segments
            WHERE session_id = ? AND ended_at_utc IS NULL
            """,
            (session_id,),
        ).fetchone()
        if segment is None:
            raise ValueError("The running study session has no active time segment.")
        duration = self._elapsed_seconds(segment["started_at_utc"], now)
        connection.execute(
            """
            UPDATE learning_session_segments
            SET ended_at_utc = ?, duration_seconds = ?
            WHERE id = ? AND ended_at_utc IS NULL
            """,
            (now, duration, segment["id"]),
        )
        return segment["segment_type"], duration

    @staticmethod
    def _normalize_text(value: object, field_name: str, max_length: int) -> str:
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be text.")
        normalized = value.strip()
        if len(normalized) > max_length:
            raise ValueError(f"{field_name} must be {max_length} characters or fewer.")
        return normalized

    @classmethod
    def _validate_course_text(
        cls, title: str, description: str, resource_url: str
    ) -> dict[str, str]:
        normalized_title = cls._normalize_text(title, "Course title", 200)
        if not normalized_title:
            raise ValueError("Enter a course title.")
        normalized_description = cls._normalize_text(
            description, "Course description", 4000
        )
        normalized_url = cls._normalize_text(resource_url, "Resource URL", 2048)
        if normalized_url:
            parsed_url = urlsplit(normalized_url)
            if (
                parsed_url.scheme.lower() not in {"http", "https"}
                or not parsed_url.netloc
            ):
                raise ValueError("Resource links must use http or https.")
        return {
            "title": normalized_title,
            "description": normalized_description,
            "resource_url": normalized_url,
        }

    @staticmethod
    def _validate_id(record_id: str, entity: str) -> str:
        if not isinstance(record_id, str):
            raise ValueError(f"A valid {entity.lower()} ID is required.")
        normalized_id = record_id.strip()
        if not normalized_id or len(normalized_id) > 64:
            raise ValueError(f"A valid {entity.lower()} ID is required.")
        return normalized_id

    @staticmethod
    def _require_active_subject(
        connection: sqlite3.Connection, subject_id: str
    ) -> None:
        row = connection.execute(
            "SELECT status FROM learning_subjects WHERE id = ?", (subject_id,)
        ).fetchone()
        if row is None:
            raise LearningRecordNotFoundError("That subject no longer exists.")
        if row["status"] != "active":
            raise ValueError("Choose an active subject for this course.")

    @staticmethod
    def _record_history(
        connection: sqlite3.Connection,
        record_type: str,
        record_id: str,
        action: str,
        now: str,
        summary: str,
    ) -> None:
        connection.execute(
            """
            INSERT INTO record_history (
                id, record_type, record_id, action, occurred_at, summary
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), record_type, record_id, action, now, summary),
        )
