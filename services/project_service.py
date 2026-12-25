import uuid
from datetime import datetime, timezone

from database import Database


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


class ProjectNotFoundError(ValueError):
    pass


class ProjectService:
    def __init__(self, database: Database) -> None:
        self._database = database

    def list_projects(self) -> list[dict[str, object]]:
        rows = self._database.connection.execute(
            """
            SELECT id, title, description, status, created_at, updated_at,
                   completed_at, archived_at,
                   (SELECT COUNT(*) FROM activities a WHERE a.project_id = projects.id)
                       AS activity_count
            FROM projects
            ORDER BY CASE status WHEN 'active' THEN 0
                                 WHEN 'completed' THEN 1 ELSE 2 END,
                     title COLLATE NOCASE
            """
        )
        return [dict(row) for row in rows]

    def create_project(self, title: str, description: str = "") -> str:
        normalized_title = self._normalize_text(title, "Project title", 200)
        if not normalized_title:
            raise ValueError("Enter a project name.")
        normalized_description = self._normalize_text(
            description, "Project description", 4000
        )
        project_id = str(uuid.uuid4())
        now = _utc_now()
        with self._database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO projects (id, title, description, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (project_id, normalized_title, normalized_description, now, now),
            )
            connection.execute(
                """
                INSERT INTO record_history (id, record_type, record_id, action, occurred_at)
                VALUES (?, 'project', ?, 'created', ?)
                """,
                (str(uuid.uuid4()), project_id, now),
            )
        return project_id

    def set_project_completed(self, project_id: str, completed: bool) -> None:
        normalized_id = self._validate_id(project_id)
        if type(completed) is not bool:
            raise ValueError("Project completion must be true or false.")
        status = "completed" if completed else "active"
        now = _utc_now()
        with self._database.transaction() as connection:
            row = connection.execute(
                "SELECT status FROM projects WHERE id = ?", (normalized_id,)
            ).fetchone()
            if row is None:
                raise ProjectNotFoundError("That project no longer exists.")
            if row["status"] == status:
                return
            connection.execute(
                """
                UPDATE projects
                SET status = ?,
                    completed_at = CASE WHEN ? = 'completed' THEN ? ELSE NULL END,
                    updated_at = ?
                WHERE id = ?
                """,
                (status, status, now, now, normalized_id),
            )
            connection.execute(
                """
                INSERT INTO record_history (id, record_type, record_id, action, occurred_at)
                VALUES (?, 'project', ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    normalized_id,
                    "completed" if completed else "reopened",
                    now,
                ),
            )

    def update_project(
        self, project_id: str, title: str, description: str = ""
    ) -> None:
        normalized_id = self._validate_id(project_id)
        normalized_title = self._normalize_text(title, "Project title", 200)
        if not normalized_title:
            raise ValueError("Enter a project name.")
        normalized_description = self._normalize_text(
            description, "Project description", 4000
        )
        now = _utc_now()
        with self._database.transaction() as connection:
            existing = connection.execute(
                "SELECT title, description FROM projects WHERE id = ?",
                (normalized_id,),
            ).fetchone()
            if existing is None:
                raise ProjectNotFoundError("That project no longer exists.")
            if (
                existing["title"] == normalized_title
                and existing["description"] == normalized_description
            ):
                return
            connection.execute(
                """
                UPDATE projects
                SET title = ?, description = ?, updated_at = ?
                WHERE id = ?
                """,
                (normalized_title, normalized_description, now, normalized_id),
            )
            connection.execute(
                """
                INSERT INTO record_history (
                    id, record_type, record_id, action, occurred_at, summary
                ) VALUES (?, 'project', ?, 'updated', ?, ?)
                """,
                (str(uuid.uuid4()), normalized_id, now, normalized_title),
            )

    def delete_project(self, project_id: str) -> None:
        normalized_id = self._validate_id(project_id)
        now = _utc_now()
        with self._database.transaction() as connection:
            existing = connection.execute(
                "SELECT title FROM projects WHERE id = ?", (normalized_id,)
            ).fetchone()
            if existing is None:
                raise ProjectNotFoundError("That project no longer exists.")
            linked_activity = connection.execute(
                "SELECT 1 FROM activities WHERE project_id = ? LIMIT 1",
                (normalized_id,),
            ).fetchone()
            if linked_activity is not None:
                raise ValueError(
                    "Move or remove this project's activities before deleting it."
                )
            connection.execute(
                """
                INSERT INTO record_history (
                    id, record_type, record_id, action, occurred_at, summary
                ) VALUES (?, 'project', ?, 'deleted', ?, ?)
                """,
                (str(uuid.uuid4()), normalized_id, now, existing["title"]),
            )
            connection.execute("DELETE FROM projects WHERE id = ?", (normalized_id,))

    @staticmethod
    def _normalize_text(value: object, field_name: str, max_length: int) -> str:
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be text.")
        normalized = value.strip()
        if len(normalized) > max_length:
            raise ValueError(f"{field_name} must be {max_length} characters or fewer.")
        return normalized

    @staticmethod
    def _validate_id(project_id: str) -> str:
        if not isinstance(project_id, str):
            raise ValueError("A valid project ID is required.")
        normalized_id = project_id.strip()
        if not normalized_id or len(normalized_id) > 64:
            raise ValueError("A valid project ID is required.")
        return normalized_id
