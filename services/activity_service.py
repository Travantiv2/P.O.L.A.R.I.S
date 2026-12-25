import sqlite3
import uuid
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import TypedDict

from database import Database


class ActivityDraft(TypedDict):
    title: str
    description: str
    notes: str
    category: str
    tags: list[str]
    project_id: str | None
    parent_activity_id: str | None
    priority: str
    starts_at_utc: str | None
    due_at_utc: str | None
    estimated_minutes: int | None


class ActivityNotFoundError(ValueError):
    pass


_PRIORITIES = {"low", "normal", "high", "urgent"}
_UPDATE_FIELDS = {
    "title",
    "description",
    "notes",
    "category",
    "tags",
    "project_id",
    "parent_activity_id",
    "priority",
    "starts_at_utc",
    "due_at_utc",
    "estimated_minutes",
}
_SORT_ORDERS = {
    "due_date": "CASE WHEN a.due_at_utc IS NULL THEN 1 ELSE 0 END, a.due_at_utc",
    "priority": """
        CASE a.priority
            WHEN 'urgent' THEN 0
            WHEN 'high' THEN 1
            WHEN 'normal' THEN 2
            ELSE 3
        END
    """,
    "created_date": "a.created_at",
    "title": "a.title COLLATE NOCASE",
}


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _normalize_datetime(value: object, field_name: str) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be an ISO 8601 date and time.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(
            f"{field_name} must use ISO 8601, including a time-zone offset."
        ) from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(
            f"{field_name} must include a time-zone offset, such as -05:00 or Z."
        )
    return parsed.astimezone(timezone.utc).isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")


def _normalize_optional_text(value: object, name: str, max_length: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{name} must be text.")
    normalized = value.strip()
    if len(normalized) > max_length:
        raise ValueError(f"{name} must be {max_length} characters or fewer.")
    return normalized


class ActivityRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    def get(
        self, activity_id: str, connection: sqlite3.Connection | None = None
    ) -> dict[str, object] | None:
        active_connection = (
            connection if connection is not None else self._database.connection
        )
        row = active_connection.execute(
            """
            SELECT a.id, a.project_id, a.parent_activity_id, a.title,
                   a.description, a.notes, a.status, a.priority,
                   a.starts_at_utc, a.due_at_utc, a.estimated_minutes,
                   a.created_at, a.updated_at, a.completed_at, a.archived_at,
                   c.name AS category, p.title AS project_title,
                   parent.title AS parent_title,
                   COALESCE((
                       SELECT SUM(te.duration_seconds)
                       FROM activity_time_entries te
                       WHERE te.activity_id = a.id
                   ), 0) AS actual_seconds,
                   (
                       SELECT te.started_at_utc
                       FROM activity_time_entries te
                       WHERE te.activity_id = a.id
                         AND te.started_at_utc IS NOT NULL
                         AND te.ended_at_utc IS NULL
                       LIMIT 1
                   ) AS active_timer_started_at_utc,
                   CASE
                       WHEN a.status IN ('open', 'in_progress')
                        AND a.due_at_utc IS NOT NULL
                        AND a.due_at_utc < ?
                       THEN 1 ELSE 0
                   END AS is_overdue
            FROM activities a
            LEFT JOIN categories c ON c.id = a.category_id
            LEFT JOIN projects p ON p.id = a.project_id
            LEFT JOIN activities parent ON parent.id = a.parent_activity_id
            WHERE a.id = ?
            """,
            (_utc_now(), activity_id),
        ).fetchone()
        if row is None:
            return None
        activity = dict(row)
        activity["tags"] = ActivityRepository._tags_for_ids(
            active_connection, [activity_id]
        ).get(activity_id, [])
        return activity

    def list_records(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        category: str | None = None,
        search: str = "",
        sort_by: str = "due_date",
        descending: bool = False,
        limit: int = 200,
    ) -> list[dict[str, object]]:
        where: list[str] = []
        parameters: list[object] = [_utc_now()]

        if status is not None:
            where.append("a.status = ?")
            parameters.append(status)
        if priority is not None:
            where.append("a.priority = ?")
            parameters.append(priority)
        if category is not None:
            where.append("c.name = ?")
            parameters.append(category)
        if search:
            where.append(
                """
                (a.title LIKE ? ESCAPE '\\'
                 OR a.description LIKE ? ESCAPE '\\'
                 OR a.notes LIKE ? ESCAPE '\\'
                 OR c.name LIKE ? ESCAPE '\\'
                 OR EXISTS (
                    SELECT 1
                    FROM activity_tags at
                    JOIN tags t ON t.id = at.tag_id
                    WHERE at.activity_id = a.id
                      AND t.name LIKE ? ESCAPE '\\'
                 ))
                """
            )
            escaped_search = (
                search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            )
            pattern = f"%{escaped_search}%"
            parameters.extend([pattern] * 5)

        where_clause = f"WHERE {' AND '.join(where)}" if where else ""
        direction = "DESC" if descending else "ASC"
        if sort_by == "due_date":
            order = (
                "CASE WHEN a.due_at_utc IS NULL THEN 1 ELSE 0 END ASC, "
                f"a.due_at_utc {direction}"
            )
        else:
            order = f"{_SORT_ORDERS[sort_by]} {direction}"
        rows = self._database.connection.execute(
            f"""
            SELECT a.id, a.project_id, a.parent_activity_id, a.title,
                   a.description, a.notes, a.status, a.priority,
                   a.starts_at_utc, a.due_at_utc, a.estimated_minutes,
                   a.created_at, a.updated_at, a.completed_at, a.archived_at,
                   c.name AS category, p.title AS project_title,
                   parent.title AS parent_title,
                   COALESCE((
                       SELECT SUM(te.duration_seconds)
                       FROM activity_time_entries te
                       WHERE te.activity_id = a.id
                   ), 0) AS actual_seconds,
                   (
                       SELECT te.started_at_utc
                       FROM activity_time_entries te
                       WHERE te.activity_id = a.id
                         AND te.started_at_utc IS NOT NULL
                         AND te.ended_at_utc IS NULL
                       LIMIT 1
                   ) AS active_timer_started_at_utc,
                   CASE
                       WHEN a.status IN ('open', 'in_progress')
                        AND a.due_at_utc IS NOT NULL
                        AND a.due_at_utc < ?
                       THEN 1 ELSE 0
                   END AS is_overdue
            FROM activities a
            LEFT JOIN categories c ON c.id = a.category_id
            LEFT JOIN projects p ON p.id = a.project_id
            LEFT JOIN activities parent ON parent.id = a.parent_activity_id
            {where_clause}
            ORDER BY {order}, a.created_at DESC
            LIMIT ?
            """,
            (*parameters, limit),
        )
        records = [dict(row) for row in rows]
        tags_by_activity = ActivityRepository._tags_for_ids(
            self._database.connection, [str(record["id"]) for record in records]
        )
        for record in records:
            record["tags"] = tags_by_activity.get(str(record["id"]), [])
        return records

    @staticmethod
    def _tags_for_ids(
        connection: sqlite3.Connection, activity_ids: list[str]
    ) -> dict[str, list[str]]:
        if not activity_ids:
            return {}
        placeholders = ", ".join("?" for _ in activity_ids)
        rows = connection.execute(
            f"""
            SELECT at.activity_id, t.name
            FROM activity_tags at
            JOIN tags t ON t.id = at.tag_id
            WHERE at.activity_id IN ({placeholders})
            ORDER BY t.name COLLATE NOCASE
            """,
            activity_ids,
        )
        tags_by_activity: dict[str, list[str]] = {}
        for row in rows:
            tags_by_activity.setdefault(row["activity_id"], []).append(row["name"])
        return tags_by_activity

    @staticmethod
    def _replace_tags(
        connection: sqlite3.Connection,
        activity_id: str,
        tags: list[str],
        now: str,
    ) -> None:
        connection.execute(
            "DELETE FROM activity_tags WHERE activity_id = ?", (activity_id,)
        )
        for name in tags:
            row = connection.execute(
                "SELECT id FROM tags WHERE name = ? COLLATE NOCASE", (name,)
            ).fetchone()
            if row is None:
                tag_id = str(uuid.uuid4())
                connection.execute(
                    "INSERT INTO tags (id, name, created_at) VALUES (?, ?, ?)",
                    (tag_id, name, now),
                )
            else:
                tag_id = row["id"]
            connection.execute(
                "INSERT INTO activity_tags (activity_id, tag_id) VALUES (?, ?)",
                (activity_id, tag_id),
            )
        connection.execute(
            """
            DELETE FROM tags
            WHERE NOT EXISTS (
                SELECT 1 FROM activity_tags WHERE activity_tags.tag_id = tags.id
            )
            """
        )

    @staticmethod
    def _category_id(
        connection: sqlite3.Connection, category: str, now: str
    ) -> str | None:
        if not category:
            return None
        row = connection.execute(
            "SELECT id FROM categories WHERE entity_type = 'activity' AND name = ?",
            (category,),
        ).fetchone()
        if row is not None:
            return row["id"]
        category_id = str(uuid.uuid4())
        connection.execute(
            """
            INSERT INTO categories (id, entity_type, name, created_at)
            VALUES (?, 'activity', ?, ?)
            """,
            (category_id, category, now),
        )
        return category_id

    @staticmethod
    def insert(
        connection: sqlite3.Connection,
        activity_id: str,
        draft: ActivityDraft,
        now: str,
    ) -> None:
        category_id = ActivityRepository._category_id(
            connection, draft["category"], now
        )
        connection.execute(
            """
            INSERT INTO activities (
                id, project_id, parent_activity_id, category_id, title,
                description, notes, status, priority, starts_at_utc, due_at_utc,
                estimated_minutes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'open', ?, ?, ?, ?, ?, ?)
            """,
            (
                activity_id,
                draft["project_id"],
                draft["parent_activity_id"],
                category_id,
                draft["title"],
                draft["description"],
                draft["notes"],
                draft["priority"],
                draft["starts_at_utc"],
                draft["due_at_utc"],
                draft["estimated_minutes"],
                now,
                now,
            ),
        )
        ActivityRepository._replace_tags(connection, activity_id, draft["tags"], now)

    @staticmethod
    def update(
        connection: sqlite3.Connection,
        activity_id: str,
        draft: ActivityDraft,
        now: str,
    ) -> None:
        category_id = ActivityRepository._category_id(
            connection, draft["category"], now
        )
        cursor = connection.execute(
            """
            UPDATE activities
            SET project_id = ?, parent_activity_id = ?, category_id = ?,
                title = ?, description = ?, notes = ?, priority = ?,
                starts_at_utc = ?, due_at_utc = ?, estimated_minutes = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                draft["project_id"],
                draft["parent_activity_id"],
                category_id,
                draft["title"],
                draft["description"],
                draft["notes"],
                draft["priority"],
                draft["starts_at_utc"],
                draft["due_at_utc"],
                draft["estimated_minutes"],
                now,
                activity_id,
            ),
        )
        if cursor.rowcount != 1:
            raise ActivityNotFoundError("That activity no longer exists.")
        ActivityRepository._replace_tags(connection, activity_id, draft["tags"], now)

    @staticmethod
    def set_status(
        connection: sqlite3.Connection,
        activity_id: str,
        status: str,
        now: str,
    ) -> None:
        cursor = connection.execute(
            """
            UPDATE activities
            SET status = ?,
                completed_at = CASE WHEN ? = 'completed' THEN ? ELSE NULL END,
                archived_at = CASE WHEN ? = 'archived' THEN ? ELSE NULL END,
                updated_at = ?
            WHERE id = ?
            """,
            (status, status, now, status, now, now, activity_id),
        )
        if cursor.rowcount != 1:
            raise ActivityNotFoundError("That activity no longer exists.")

    @staticmethod
    def add_history(
        connection: sqlite3.Connection,
        activity_id: str | None,
        title: str,
        action: str,
        now: str,
        details: str = "",
        record_action: str | None = None,
    ) -> None:
        connection.execute(
            """
            INSERT INTO activity_history (
                id, activity_id, activity_title, action, occurred_at, details
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), activity_id, title, action, now, details),
        )
        connection.execute(
            """
            INSERT INTO record_history (
                id, record_type, record_id, action, occurred_at, summary
            ) VALUES (?, 'activity', ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                activity_id or "",
                record_action or action,
                now,
                details,
            ),
        )


class ActivityService:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._repository = ActivityRepository(database)

    def create_activity(self, payload: Mapping[str, object]) -> str:
        draft = self._validate_draft(payload)
        activity_id = str(uuid.uuid4())
        now = _utc_now()
        with self._database.transaction() as connection:
            self._validate_associations(connection, activity_id, draft)
            self._repository.insert(connection, activity_id, draft, now)
            self._repository.add_history(connection, activity_id, draft["title"], "created", now)
        return activity_id

    def get_activity(self, activity_id: str) -> dict[str, object]:
        normalized_id = self._validate_id(activity_id)
        activity = self._repository.get(normalized_id)
        if activity is None:
            raise ActivityNotFoundError("That activity no longer exists.")
        return activity

    def list_activity_history(
        self, activity_id: str, *, limit: int = 100
    ) -> list[dict[str, str]]:
        normalized_id = self._validate_id(activity_id)
        if type(limit) is not int or not 1 <= limit <= 200:
            raise ValueError("Activity history limits must be between 1 and 200.")
        rows = self._database.connection.execute(
            """
            SELECT activity_title, action, occurred_at, details
            FROM activity_history
            WHERE activity_id = ?
            ORDER BY occurred_at DESC, id DESC
            LIMIT ?
            """,
            (normalized_id, limit),
        )
        return [dict(row) for row in rows]

    def get_active_activity_timer(self) -> dict[str, str] | None:
        row = self._database.connection.execute(
            """
            SELECT id, activity_id, started_at_utc
            FROM activity_time_entries
            WHERE started_at_utc IS NOT NULL AND ended_at_utc IS NULL
            """
        ).fetchone()
        return dict(row) if row is not None else None

    def start_activity_timer(self, activity_id: str) -> None:
        normalized_id = self._validate_id(activity_id)
        now = _utc_now()
        with self._database.transaction() as connection:
            activity = connection.execute(
                "SELECT title, status FROM activities WHERE id = ?",
                (normalized_id,),
            ).fetchone()
            if activity is None:
                raise ActivityNotFoundError("That activity no longer exists.")
            if activity["status"] not in {"open", "in_progress"}:
                raise ValueError("Only open activities can have a running timer.")
            active = connection.execute(
                """
                SELECT a.id, a.title
                FROM activity_time_entries te
                JOIN activities a ON a.id = te.activity_id
                WHERE te.started_at_utc IS NOT NULL AND te.ended_at_utc IS NULL
                """
            ).fetchone()
            if active is not None:
                if active["id"] == normalized_id:
                    raise ValueError("This activity's timer is already running.")
                raise ValueError("Stop the running timer before starting another.")
            connection.execute(
                """
                INSERT INTO activity_time_entries (
                    id, activity_id, started_at_utc, ended_at_utc,
                    duration_seconds, notes, created_at
                ) VALUES (?, ?, ?, NULL, 0, '', ?)
                """,
                (str(uuid.uuid4()), normalized_id, now, now),
            )
            ActivityRepository.add_history(
                connection,
                normalized_id,
                activity["title"],
                "updated",
                now,
                "Timer started.",
                record_action="timer_started",
            )

    def stop_activity_timer(self, activity_id: str) -> int:
        normalized_id = self._validate_id(activity_id)
        now = _utc_now()
        with self._database.transaction() as connection:
            activity = connection.execute(
                "SELECT title FROM activities WHERE id = ?", (normalized_id,)
            ).fetchone()
            if activity is None:
                raise ActivityNotFoundError("That activity no longer exists.")
            timer = connection.execute(
                """
                SELECT id, started_at_utc
                FROM activity_time_entries
                WHERE activity_id = ?
                  AND started_at_utc IS NOT NULL
                  AND ended_at_utc IS NULL
                """,
                (normalized_id,),
            ).fetchone()
            if timer is None:
                raise ValueError("This activity has no running timer.")
            duration_seconds = self._elapsed_seconds(timer["started_at_utc"], now)
            connection.execute(
                """
                UPDATE activity_time_entries
                SET ended_at_utc = ?, duration_seconds = ?
                WHERE id = ? AND ended_at_utc IS NULL
                """,
                (now, duration_seconds, timer["id"]),
            )
            ActivityRepository.add_history(
                connection,
                normalized_id,
                activity["title"],
                "updated",
                now,
                f"Tracked {duration_seconds} seconds.",
                record_action="timer_stopped",
            )
        return duration_seconds

    def list_activities(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        category: str | None = None,
        search: str = "",
        sort_by: str = "due_date",
        descending: bool = False,
        limit: int = 200,
    ) -> list[dict[str, object]]:
        if status is not None and status not in {
            "open", "in_progress", "completed", "archived", "cancelled"
        }:
            raise ValueError("Choose a supported activity status.")
        if priority is not None and priority not in _PRIORITIES:
            raise ValueError("Choose a supported activity priority.")
        if sort_by not in _SORT_ORDERS:
            raise ValueError("Choose a supported activity sort order.")
        if type(descending) is not bool:
            raise ValueError("Sort direction must be true or false.")
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("Activity list limits must be between 1 and 500.")
        normalized_search = _normalize_optional_text(search, "Search", 200)
        normalized_category = _normalize_optional_text(category, "Category", 80)
        return self._repository.list_records(
            status=status,
            priority=priority,
            category=normalized_category or None,
            search=normalized_search,
            sort_by=sort_by,
            descending=descending,
            limit=limit,
        )

    def update_activity(
        self, activity_id: str, payload: Mapping[str, object]
    ) -> None:
        normalized_id = self._validate_id(activity_id)
        draft = self._validate_draft(payload)
        existing = self.get_activity(normalized_id)
        action = (
            "rescheduled"
            if (
                existing["starts_at_utc"] != draft["starts_at_utc"]
                or existing["due_at_utc"] != draft["due_at_utc"]
            )
            else "updated"
        )
        now = _utc_now()
        with self._database.transaction() as connection:
            self._validate_associations(connection, normalized_id, draft)
            children = connection.execute(
                "SELECT project_id FROM activities WHERE parent_activity_id = ?",
                (normalized_id,),
            )
            if any(row["project_id"] != draft["project_id"] for row in children):
                raise ValueError("Move subtasks before changing this activity's project.")
            self._repository.update(connection, normalized_id, draft, now)
            self._repository.add_history(
                connection, normalized_id, draft["title"], action, now
            )

    def complete_activity(self, activity_id: str) -> None:
        self._change_status(activity_id, "completed", "completed")

    def reopen_activity(self, activity_id: str) -> None:
        self._change_status(activity_id, "open", "reopened")

    def archive_activity(self, activity_id: str) -> None:
        self._change_status(activity_id, "archived", "archived")

    def restore_activity(self, activity_id: str) -> None:
        self._change_status(activity_id, "open", "restored")

    def delete_activity(self, activity_id: str) -> None:
        normalized_id = self._validate_id(activity_id)
        existing = self.get_activity(normalized_id)
        now = _utc_now()
        with self._database.transaction() as connection:
            running_timer = connection.execute(
                """
                SELECT 1 FROM activity_time_entries
                WHERE activity_id = ?
                  AND started_at_utc IS NOT NULL
                  AND ended_at_utc IS NULL
                """,
                (normalized_id,),
            ).fetchone()
            if running_timer is not None:
                raise ValueError("Stop this activity's timer before deleting it.")
            child = connection.execute(
                "SELECT 1 FROM activities WHERE parent_activity_id = ? LIMIT 1",
                (normalized_id,),
            ).fetchone()
            if child is not None:
                raise ValueError("Move or delete this activity's subtasks first.")
            self._repository.add_history(
                connection, normalized_id, str(existing["title"]), "deleted", now
            )
            cursor = connection.execute(
                "DELETE FROM activities WHERE id = ?", (normalized_id,)
            )
            if cursor.rowcount != 1:
                raise ActivityNotFoundError("That activity no longer exists.")
            connection.execute(
                """
                DELETE FROM tags
                WHERE NOT EXISTS (
                    SELECT 1 FROM activity_tags WHERE activity_tags.tag_id = tags.id
                )
                """
            )

    def duplicate_activity(self, activity_id: str) -> str:
        existing = self.get_activity(activity_id)
        draft = self._validate_draft(
            {
                "title": f"{existing['title']} (copy)",
                "description": existing["description"],
                "notes": existing["notes"],
                "category": existing["category"] or "",
                "tags": existing["tags"],
                "project_id": existing["project_id"],
                "parent_activity_id": existing["parent_activity_id"],
                "priority": existing["priority"],
                "starts_at_utc": existing["starts_at_utc"],
                "due_at_utc": existing["due_at_utc"],
                "estimated_minutes": existing["estimated_minutes"],
            }
        )
        return self.create_activity(draft)

    def _change_status(self, activity_id: str, status: str, action: str) -> None:
        normalized_id = self._validate_id(activity_id)
        existing = self.get_activity(normalized_id)
        if existing["status"] == status:
            return
        now = _utc_now()
        with self._database.transaction() as connection:
            if status in {"completed", "archived"}:
                timer = connection.execute(
                    """
                    SELECT id, started_at_utc
                    FROM activity_time_entries
                    WHERE activity_id = ?
                      AND started_at_utc IS NOT NULL
                      AND ended_at_utc IS NULL
                    """,
                    (normalized_id,),
                ).fetchone()
                if timer is not None:
                    duration_seconds = self._elapsed_seconds(
                        timer["started_at_utc"], now
                    )
                    connection.execute(
                        """
                        UPDATE activity_time_entries
                        SET ended_at_utc = ?, duration_seconds = ?
                        WHERE id = ? AND ended_at_utc IS NULL
                        """,
                        (now, duration_seconds, timer["id"]),
                    )
                    ActivityRepository.add_history(
                        connection,
                        normalized_id,
                        str(existing["title"]),
                        "updated",
                        now,
                        f"Tracked {duration_seconds} seconds when activity was {action}.",
                        record_action="timer_stopped",
                    )
            self._repository.set_status(connection, normalized_id, status, now)
            self._repository.add_history(
                connection, normalized_id, str(existing["title"]), action, now
            )

    @staticmethod
    def _elapsed_seconds(started_at_utc: str, ended_at_utc: str) -> int:
        started = datetime.fromisoformat(started_at_utc.replace("Z", "+00:00"))
        ended = datetime.fromisoformat(ended_at_utc.replace("Z", "+00:00"))
        if ended < started:
            raise ValueError(
                "The system clock moved backwards; the timer was left running."
            )
        return int((ended - started).total_seconds())

    @staticmethod
    def _validate_associations(
        connection: sqlite3.Connection,
        activity_id: str,
        draft: ActivityDraft,
    ) -> None:
        project_id = draft["project_id"]
        if project_id is not None and connection.execute(
            "SELECT 1 FROM projects WHERE id = ?", (project_id,)
        ).fetchone() is None:
            raise ValueError("Choose an existing project.")

        parent_id = draft["parent_activity_id"]
        if parent_id is None:
            return
        if parent_id == activity_id:
            raise ValueError("An activity cannot be its own subtask parent.")
        parent = connection.execute(
            "SELECT project_id, parent_activity_id FROM activities WHERE id = ?",
            (parent_id,),
        ).fetchone()
        if parent is None:
            raise ActivityNotFoundError("The selected parent activity no longer exists.")
        if project_id is None and parent["project_id"] is not None:
            project_id = parent["project_id"]
            draft["project_id"] = project_id
        elif project_id != parent["project_id"]:
            raise ValueError("A subtask must use the same project as its parent.")

        ancestor_id = parent_id
        visited: set[str] = set()
        while ancestor_id is not None:
            if ancestor_id == activity_id:
                raise ValueError("This subtask would create a parent/child cycle.")
            if ancestor_id in visited:
                raise ValueError("The existing activity hierarchy contains a cycle.")
            visited.add(ancestor_id)
            ancestor = connection.execute(
                "SELECT parent_activity_id FROM activities WHERE id = ?",
                (ancestor_id,),
            ).fetchone()
            ancestor_id = ancestor["parent_activity_id"] if ancestor else None

    @staticmethod
    def _validate_id(activity_id: str) -> str:
        normalized_id = activity_id.strip()
        if not normalized_id or len(normalized_id) > 64:
            raise ValueError("A valid activity ID is required.")
        return normalized_id

    @staticmethod
    def _validate_draft(payload: Mapping[str, object]) -> ActivityDraft:
        if set(payload) - _UPDATE_FIELDS:
            unknown = sorted(set(payload) - _UPDATE_FIELDS)
            raise ValueError(f"Unsupported activity fields: {', '.join(unknown)}.")
        title_value = payload.get("title")
        if not isinstance(title_value, str):
            raise ValueError("Enter an activity title.")
        title = title_value.strip()
        if not title:
            raise ValueError("Enter an activity title.")
        if len(title) > 200:
            raise ValueError("Activity titles must be 200 characters or fewer.")

        description = _normalize_optional_text(
            payload.get("description"), "Description", 4000
        )
        notes = _normalize_optional_text(payload.get("notes"), "Notes", 10000)
        category = _normalize_optional_text(payload.get("category"), "Category", 80)
        tags_value = payload.get("tags", [])
        if not isinstance(tags_value, list) or len(tags_value) > 20:
            raise ValueError("An activity may have up to 20 text tags.")
        tags: list[str] = []
        seen_tags: set[str] = set()
        for tag_value in tags_value:
            tag = _normalize_optional_text(tag_value, "Tag", 40)
            normalized_tag = tag.casefold()
            if tag and normalized_tag not in seen_tags:
                tags.append(tag)
                seen_tags.add(normalized_tag)
        priority_value = payload.get("priority", "normal")
        if not isinstance(priority_value, str) or priority_value not in _PRIORITIES:
            raise ValueError("Choose a supported activity priority.")

        starts_at_utc = _normalize_datetime(
            payload.get("starts_at_utc"), "Start date and time"
        )
        due_at_utc = _normalize_datetime(payload.get("due_at_utc"), "Due date and time")
        if (
            starts_at_utc is not None
            and due_at_utc is not None
            and starts_at_utc > due_at_utc
        ):
            raise ValueError("The due date and time cannot be before the start.")

        estimate_value = payload.get("estimated_minutes")
        if estimate_value in (None, ""):
            estimated_minutes = None
        elif type(estimate_value) is int and estimate_value > 0:
            estimated_minutes = estimate_value
        else:
            raise ValueError("Estimated duration must be a positive whole number of minutes.")

        project_id = ActivityService._normalize_optional_id(
            payload.get("project_id"), "Project ID"
        )
        parent_activity_id = ActivityService._normalize_optional_id(
            payload.get("parent_activity_id"), "Parent activity ID"
        )

        return {
            "title": title,
            "description": description,
            "notes": notes,
            "category": category,
            "tags": tags,
            "project_id": project_id,
            "parent_activity_id": parent_activity_id,
            "priority": priority_value,
            "starts_at_utc": starts_at_utc,
            "due_at_utc": due_at_utc,
            "estimated_minutes": estimated_minutes,
        }

    @staticmethod
    def _normalize_optional_id(value: object, field_name: str) -> str | None:
        if value in (None, ""):
            return None
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be text.")
        normalized = value.strip()
        if not normalized or len(normalized) > 64:
            raise ValueError(f"{field_name} is not valid.")
        return normalized
