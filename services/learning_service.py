import sqlite3
import uuid
from datetime import datetime, timezone
from urllib.parse import urlsplit

from database import Database


_COURSE_STATUSES = {"not_started", "in_progress", "completed", "paused", "archived"}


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
