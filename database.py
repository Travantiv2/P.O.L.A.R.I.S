import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator


SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    display_name TEXT NOT NULL DEFAULT '',
    time_zone TEXT NOT NULL DEFAULT 'UTC',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS categories (
    id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL CHECK (entity_type IN (
        'activity', 'project', 'course', 'goal', 'event'
    )),
    name TEXT NOT NULL,
    color TEXT,
    created_at TEXT NOT NULL,
    UNIQUE (entity_type, name)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS tags (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'completed', 'archived')),
    category_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    archived_at TEXT
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS activities (
    id TEXT PRIMARY KEY,
    project_id TEXT REFERENCES projects(id) ON DELETE SET NULL,
    parent_activity_id TEXT REFERENCES activities(id) ON DELETE CASCADE,
    category_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'in_progress', 'completed', 'archived', 'cancelled')),
    priority TEXT NOT NULL DEFAULT 'normal'
        CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    starts_at_utc TEXT,
    due_at_utc TEXT,
    estimated_minutes INTEGER CHECK (estimated_minutes IS NULL OR estimated_minutes >= 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    archived_at TEXT,
    CHECK (starts_at_utc IS NULL OR due_at_utc IS NULL OR starts_at_utc <= due_at_utc),
    CHECK (parent_activity_id IS NULL OR parent_activity_id != id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS activity_tags (
    activity_id TEXT NOT NULL REFERENCES activities(id) ON DELETE CASCADE,
    tag_id TEXT NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (activity_id, tag_id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS activity_time_entries (
    id TEXT PRIMARY KEY,
    activity_id TEXT NOT NULL REFERENCES activities(id) ON DELETE CASCADE,
    started_at_utc TEXT,
    ended_at_utc TEXT,
    duration_seconds INTEGER NOT NULL CHECK (duration_seconds >= 0),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    CHECK (started_at_utc IS NULL OR ended_at_utc IS NULL OR started_at_utc <= ended_at_utc)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS activity_history (
    id TEXT PRIMARY KEY,
    activity_id TEXT REFERENCES activities(id) ON DELETE SET NULL,
    activity_title TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN (
        'created', 'updated', 'completed', 'reopened', 'archived',
        'restored', 'deleted', 'rescheduled'
    )),
    occurred_at TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT ''
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS learning_subjects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (length(trim(name)) > 0),
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'archived')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    archived_at TEXT
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS courses (
    id TEXT PRIMARY KEY,
    subject_id TEXT NOT NULL REFERENCES learning_subjects(id) ON DELETE CASCADE,
    category_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    resource_url TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'not_started'
        CHECK (status IN ('not_started', 'in_progress', 'completed', 'paused', 'archived')),
    priority TEXT NOT NULL DEFAULT 'normal'
        CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    target_date TEXT,
    progress_percent INTEGER NOT NULL DEFAULT 0 CHECK (progress_percent BETWEEN 0 AND 100),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    archived_at TEXT
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS learning_goals (
    id TEXT PRIMARY KEY,
    subject_id TEXT REFERENCES learning_subjects(id) ON DELETE SET NULL,
    course_id TEXT REFERENCES courses(id) ON DELETE SET NULL,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'completed', 'paused', 'archived')),
    priority TEXT NOT NULL DEFAULT 'normal'
        CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    target_date TEXT,
    progress_percent INTEGER NOT NULL DEFAULT 0 CHECK (progress_percent BETWEEN 0 AND 100),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    archived_at TEXT
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS learning_modules (
    id TEXT PRIMARY KEY,
    course_id TEXT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    position INTEGER NOT NULL DEFAULT 0 CHECK (position >= 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (course_id, position)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS learning_lessons (
    id TEXT PRIMARY KEY,
    module_id TEXT NOT NULL REFERENCES learning_modules(id) ON DELETE CASCADE,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    position INTEGER NOT NULL DEFAULT 0 CHECK (position >= 0),
    status TEXT NOT NULL DEFAULT 'not_started'
        CHECK (status IN ('not_started', 'completed')),
    completed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (module_id, position)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS learning_sessions (
    id TEXT PRIMARY KEY,
    subject_id TEXT REFERENCES learning_subjects(id) ON DELETE SET NULL,
    course_id TEXT REFERENCES courses(id) ON DELETE SET NULL,
    learning_goal_id TEXT REFERENCES learning_goals(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'stopped'
        CHECK (status IN ('running', 'paused', 'stopped')),
    started_at_utc TEXT NOT NULL,
    ended_at_utc TEXT,
    elapsed_seconds INTEGER NOT NULL DEFAULT 0 CHECK (elapsed_seconds >= 0),
    notes TEXT NOT NULL DEFAULT '',
    reflection TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (ended_at_utc IS NULL OR started_at_utc <= ended_at_utc)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS learning_session_segments (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES learning_sessions(id) ON DELETE CASCADE,
    segment_type TEXT NOT NULL CHECK (segment_type IN ('focus', 'break')),
    started_at_utc TEXT NOT NULL,
    ended_at_utc TEXT,
    duration_seconds INTEGER NOT NULL DEFAULT 0 CHECK (duration_seconds >= 0),
    CHECK (ended_at_utc IS NULL OR started_at_utc <= ended_at_utc)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS goals (
    id TEXT PRIMARY KEY,
    category_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'paused', 'completed', 'archived')),
    priority TEXT NOT NULL DEFAULT 'normal'
        CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    target_date TEXT,
    target_value REAL,
    current_value REAL NOT NULL DEFAULT 0,
    unit TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    archived_at TEXT,
    CHECK (target_value IS NULL OR target_value >= 0),
    CHECK (current_value >= 0)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS goal_activities (
    goal_id TEXT NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    activity_id TEXT NOT NULL REFERENCES activities(id) ON DELETE CASCADE,
    PRIMARY KEY (goal_id, activity_id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS goal_learning_goals (
    goal_id TEXT NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    learning_goal_id TEXT NOT NULL REFERENCES learning_goals(id) ON DELETE CASCADE,
    PRIMARY KEY (goal_id, learning_goal_id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS milestones (
    id TEXT PRIMARY KEY,
    goal_id TEXT NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    position INTEGER NOT NULL DEFAULT 0 CHECK (position >= 0),
    target_date TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'completed')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    UNIQUE (goal_id, position)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS goal_progress_history (
    id TEXT PRIMARY KEY,
    goal_id TEXT REFERENCES goals(id) ON DELETE SET NULL,
    goal_title TEXT NOT NULL,
    previous_value REAL,
    new_value REAL NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    occurred_at TEXT NOT NULL
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS routines (
    id TEXT PRIMARY KEY,
    category_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'paused', 'archived')),
    recurrence TEXT NOT NULL CHECK (recurrence IN ('daily', 'weekly', 'interval')),
    interval_days INTEGER NOT NULL DEFAULT 1 CHECK (interval_days > 0),
    preferred_time TEXT,
    start_date TEXT NOT NULL,
    end_date TEXT,
    target_quantity REAL CHECK (target_quantity IS NULL OR target_quantity > 0),
    target_unit TEXT NOT NULL DEFAULT '',
    duration_target_minutes INTEGER CHECK (
        duration_target_minutes IS NULL OR duration_target_minutes > 0
    ),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    archived_at TEXT,
    CHECK (end_date IS NULL OR start_date <= end_date)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS routine_weekdays (
    routine_id TEXT NOT NULL REFERENCES routines(id) ON DELETE CASCADE,
    weekday INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),
    PRIMARY KEY (routine_id, weekday)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS routine_occurrences (
    id TEXT PRIMARY KEY,
    routine_id TEXT NOT NULL REFERENCES routines(id) ON DELETE CASCADE,
    occurrence_date TEXT NOT NULL,
    occurrence_index INTEGER NOT NULL DEFAULT 1 CHECK (occurrence_index > 0),
    status TEXT NOT NULL DEFAULT 'planned'
        CHECK (status IN ('planned', 'completed', 'skipped', 'missed')),
    scheduled_at_utc TEXT,
    completed_at_utc TEXT,
    quantity REAL CHECK (quantity IS NULL OR quantity >= 0),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (routine_id, occurrence_date, occurrence_index)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS schedule_events (
    id TEXT PRIMARY KEY,
    activity_id TEXT REFERENCES activities(id) ON DELETE SET NULL,
    learning_session_id TEXT REFERENCES learning_sessions(id) ON DELETE SET NULL,
    routine_occurrence_id TEXT REFERENCES routine_occurrences(id) ON DELETE SET NULL,
    goal_id TEXT REFERENCES goals(id) ON DELETE SET NULL,
    category_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    time_zone TEXT NOT NULL,
    starts_at_utc TEXT,
    ends_at_utc TEXT,
    all_day INTEGER NOT NULL DEFAULT 0 CHECK (all_day IN (0, 1)),
    status TEXT NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'cancelled')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    cancelled_at TEXT,
    CHECK ((starts_at_utc IS NULL AND ends_at_utc IS NULL) OR
           (starts_at_utc IS NOT NULL AND ends_at_utc IS NOT NULL AND starts_at_utc <= ends_at_utc))
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS schedule_recurrences (
    id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL UNIQUE REFERENCES schedule_events(id) ON DELETE CASCADE,
    frequency TEXT NOT NULL CHECK (frequency IN ('daily', 'weekly', 'monthly', 'yearly')),
    interval_count INTEGER NOT NULL DEFAULT 1 CHECK (interval_count > 0),
    starts_on TEXT NOT NULL,
    ends_on TEXT,
    occurrence_count INTEGER CHECK (occurrence_count IS NULL OR occurrence_count > 0),
    CHECK (ends_on IS NULL OR starts_on <= ends_on)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS schedule_recurrence_weekdays (
    recurrence_id TEXT NOT NULL REFERENCES schedule_recurrences(id) ON DELETE CASCADE,
    weekday INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),
    PRIMARY KEY (recurrence_id, weekday)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS schedule_event_exceptions (
    id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL REFERENCES schedule_events(id) ON DELETE CASCADE,
    original_occurrence TEXT NOT NULL,
    exception_type TEXT NOT NULL CHECK (exception_type IN ('cancelled', 'rescheduled')),
    starts_at_utc TEXT,
    ends_at_utc TEXT,
    UNIQUE (event_id, original_occurrence),
    CHECK ((exception_type = 'cancelled' AND starts_at_utc IS NULL AND ends_at_utc IS NULL) OR
           (exception_type = 'rescheduled' AND starts_at_utc IS NOT NULL AND
            ends_at_utc IS NOT NULL AND starts_at_utc <= ends_at_utc))
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS schedule_event_history (
    id TEXT PRIMARY KEY,
    event_id TEXT REFERENCES schedule_events(id) ON DELETE SET NULL,
    event_title TEXT NOT NULL,
    previous_start_utc TEXT,
    new_start_utc TEXT,
    occurred_at TEXT NOT NULL
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS reminders (
    id TEXT PRIMARY KEY,
    activity_id TEXT REFERENCES activities(id) ON DELETE CASCADE,
    learning_goal_id TEXT REFERENCES learning_goals(id) ON DELETE CASCADE,
    learning_session_id TEXT REFERENCES learning_sessions(id) ON DELETE CASCADE,
    routine_id TEXT REFERENCES routines(id) ON DELETE CASCADE,
    goal_id TEXT REFERENCES goals(id) ON DELETE CASCADE,
    schedule_event_id TEXT REFERENCES schedule_events(id) ON DELETE CASCADE,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    scheduled_at_utc TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'scheduled'
        CHECK (status IN ('scheduled', 'dismissed', 'cancelled')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (
        (activity_id IS NOT NULL) +
        (learning_goal_id IS NOT NULL) +
        (learning_session_id IS NOT NULL) +
        (routine_id IS NOT NULL) +
        (goal_id IS NOT NULL) +
        (schedule_event_id IS NOT NULL) = 1
    )
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,
    reminder_id TEXT REFERENCES reminders(id) ON DELETE SET NULL,
    delivery_key TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '',
    delivered_at_utc TEXT NOT NULL,
    read_at_utc TEXT,
    dismissed_at_utc TEXT,
    snoozed_until_utc TEXT
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS achievements (
    id TEXT PRIMARY KEY,
    key TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    metric TEXT NOT NULL,
    threshold REAL NOT NULL CHECK (threshold > 0),
    enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1))
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS achievement_unlocks (
    achievement_id TEXT NOT NULL REFERENCES achievements(id) ON DELETE RESTRICT,
    unlocked_at TEXT NOT NULL,
    PRIMARY KEY (achievement_id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS experience_transactions (
    id TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,
    amount INTEGER NOT NULL CHECK (amount > 0),
    source_type TEXT NOT NULL,
    source_id TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT ''
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS attachments (
    id TEXT PRIMARY KEY,
    record_type TEXT NOT NULL CHECK (record_type IN (
        'activity', 'project', 'subject', 'course', 'learning_goal',
        'routine', 'event', 'goal', 'milestone'
    )),
    record_id TEXT NOT NULL,
    stored_name TEXT NOT NULL UNIQUE,
    original_name TEXT NOT NULL,
    media_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL CHECK (size_bytes >= 0),
    created_at TEXT NOT NULL
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS record_history (
    id TEXT PRIMARY KEY,
    record_type TEXT NOT NULL,
    record_id TEXT NOT NULL,
    action TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT ''
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS idx_activities_status_due
    ON activities(status, due_at_utc);
CREATE INDEX IF NOT EXISTS idx_activities_project
    ON activities(project_id);
CREATE INDEX IF NOT EXISTS idx_activity_time_activity
    ON activity_time_entries(activity_id, started_at_utc);
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_running_activity_timer
    ON activity_time_entries ((1))
    WHERE started_at_utc IS NOT NULL AND ended_at_utc IS NULL;
CREATE INDEX IF NOT EXISTS idx_courses_subject_status
    ON courses(subject_id, status);
CREATE INDEX IF NOT EXISTS idx_learning_sessions_start
    ON learning_sessions(started_at_utc);
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_running_learning_session
    ON learning_sessions(status) WHERE status = 'running';
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_open_learning_session_segment
    ON learning_session_segments(session_id) WHERE ended_at_utc IS NULL;
CREATE INDEX IF NOT EXISTS idx_goals_status_target
    ON goals(status, target_date);
CREATE INDEX IF NOT EXISTS idx_milestones_goal_position
    ON milestones(goal_id, position);
CREATE INDEX IF NOT EXISTS idx_routines_status
    ON routines(status);
CREATE INDEX IF NOT EXISTS idx_routine_occurrences_date_status
    ON routine_occurrences(occurrence_date, status);
CREATE INDEX IF NOT EXISTS idx_schedule_events_start
    ON schedule_events(starts_at_utc, ends_at_utc);
CREATE INDEX IF NOT EXISTS idx_reminders_due_status
    ON reminders(status, scheduled_at_utc);
CREATE INDEX IF NOT EXISTS idx_notifications_delivered
    ON notifications(delivered_at_utc);
CREATE INDEX IF NOT EXISTS idx_record_history_record
    ON record_history(record_type, record_id, occurred_at);
"""


def default_database_path() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    data_directory = (
        Path(local_app_data) / "POLARIS"
        if local_app_data
        else Path.home() / ".polaris"
    )
    return data_directory / "polaris-organizer.db"


class Database:
    def __init__(self, database_file: str | Path | None = None) -> None:
        self.path = Path(database_file) if database_file else default_database_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._connection: sqlite3.Connection | None = sqlite3.connect(
            self.path, timeout=5.0
        )
        self._connection.row_factory = sqlite3.Row
        self._savepoint_number = 0

        try:
            self._connection.execute("PRAGMA journal_mode = DELETE")
            self._connection.execute("PRAGMA synchronous = FULL")
            self._connection.execute("PRAGMA foreign_keys = ON")
            self._connection.execute("PRAGMA busy_timeout = 5000")
            self._initialize_schema()
        except sqlite3.Error:
            self.close()
            raise

    @property
    def connection(self) -> sqlite3.Connection:
        if self._connection is None:
            raise RuntimeError("The P.O.L.A.R.I.S database is closed.")
        return self._connection

    def _initialize_schema(self) -> None:
        connection = self.connection
        try:
            connection.executescript(f"BEGIN IMMEDIATE;\n{SCHEMA}\nCOMMIT;")
        except sqlite3.Error:
            if connection.in_transaction:
                connection.rollback()
            raise

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection, None, None]:
        connection = self.connection
        if connection.in_transaction:
            self._savepoint_number += 1
            savepoint = f"polaris_savepoint_{self._savepoint_number}"
            connection.execute(f"SAVEPOINT {savepoint}")
            try:
                yield connection
                connection.execute(f"RELEASE SAVEPOINT {savepoint}")
            except BaseException:
                connection.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
                connection.execute(f"RELEASE SAVEPOINT {savepoint}")
                raise
            return

        with connection:
            yield connection

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None
