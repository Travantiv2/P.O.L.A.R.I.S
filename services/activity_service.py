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
                   c.name AS category,
                   CASE
                       WHEN a.status IN ('open', 'in_progress')
                        AND a.due_at_utc IS NOT NULL
                        AND a.due_at_utc < ?
                       THEN 1 ELSE 0
                   END AS is_overdue
            FROM activities a
            LEFT JOIN categories c ON c.id = a.category_id
            WHERE a.id = ?
            """,
            (_utc_now(), activity_id),
        ).fetchone()
        return dict(row) if row is not None else None

    def list(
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
                 OR c.name LIKE ? ESCAPE '\\')
                """
            )
            escaped_search = (
                search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            )
            pattern = f"%{escaped_search}%"
            parameters.extend([pattern] * 4)

        where_clause = f"WHERE {' AND '.join(where)}" if where else ""
        order = _SORT_ORDERS[sort_by]
        direction = "DESC" if descending else "ASC"
        rows = self._database.connection.execute(
            f"""
            SELECT a.id, a.project_id, a.parent_activity_id, a.title,
                   a.description, a.notes, a.status, a.priority,
                   a.starts_at_utc, a.due_at_utc, a.estimated_minutes,
                   a.created_at, a.updated_at, a.completed_at, a.archived_at,
                   c.name AS category,
                   CASE
                       WHEN a.status IN ('open', 'in_progress')
                        AND a.due_at_utc IS NOT NULL
                        AND a.due_at_utc < ?
                       THEN 1 ELSE 0
                   END AS is_overdue
            FROM activities a
            LEFT JOIN categories c ON c.id = a.category_id
            {where_clause}
            ORDER BY {order} {direction}, a.created_at DESC
            LIMIT ?
            """,
            (*parameters, limit),
        )
        return [dict(row) for row in rows]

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
                id, category_id, title, description, notes, status, priority,
                starts_at_utc, due_at_utc, estimated_minutes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, 'open', ?, ?, ?, ?, ?, ?)
            """,
            (
                activity_id,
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
            SET category_id = ?, title = ?, description = ?, notes = ?,
                priority = ?, starts_at_utc = ?, due_at_utc = ?,
                estimated_minutes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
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
    ) -> None:
        connection.execute(
            """
            INSERT INTO activity_history (id, activity_id, activity_title, action, occurred_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), activity_id, title, action, now),
        )
        connection.execute(
            """
            INSERT INTO record_history (id, record_type, record_id, action, occurred_at)
            VALUES (?, 'activity', ?, ?, ?)
            """,
            (str(uuid.uuid4()), activity_id or "", action, now),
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
            SELECT activity_title, action, occurred_at
            FROM activity_history
            WHERE activity_id = ?
            ORDER BY occurred_at DESC, id DESC
            LIMIT ?
            """,
            (normalized_id, limit),
        )
        return [dict(row) for row in rows]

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
        return self._repository.list(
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
            self._repository.add_history(
                connection, normalized_id, str(existing["title"]), "deleted", now
            )
            cursor = connection.execute(
                "DELETE FROM activities WHERE id = ?", (normalized_id,)
            )
            if cursor.rowcount != 1:
                raise ActivityNotFoundError("That activity no longer exists.")

    def duplicate_activity(self, activity_id: str) -> str:
        existing = self.get_activity(activity_id)
        draft = self._validate_draft(
            {
                "title": f"{existing['title']} (copy)",
                "description": existing["description"],
                "notes": existing["notes"],
                "category": existing["category"] or "",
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
            self._repository.set_status(connection, normalized_id, status, now)
            self._repository.add_history(
                connection, normalized_id, str(existing["title"]), action, now
            )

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

        return {
            "title": title,
            "description": description,
            "notes": notes,
            "category": category,
            "priority": priority_value,
            "starts_at_utc": starts_at_utc,
            "due_at_utc": due_at_utc,
            "estimated_minutes": estimated_minutes,
        }
