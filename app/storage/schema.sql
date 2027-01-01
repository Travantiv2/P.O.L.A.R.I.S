-- P.O.L.A.R.I.S. database schema (structure only, no user data)
-- Rules used everywhere:
--   *_at columns are UTC Unix seconds (small and fast to compare)
--   *_day columns are the user's local date, 'YYYY-MM-DD'
--   money is stored in cents, never as decimals
--   repeating things are stored once as a rule, not as thousands of future rows

CREATE TABLE IF NOT EXISTS schema_version (
    version     INTEGER PRIMARY KEY,
    applied_at  INTEGER NOT NULL DEFAULT (unixepoch())
);

-- ---------- Personal data ----------
CREATE TABLE IF NOT EXISTS profile (
    id            INTEGER PRIMARY KEY CHECK (id = 1),
    display_name  TEXT,
    first_name    TEXT,
    last_name     TEXT,
    birthday      TEXT,
    occupation    TEXT,
    timezone      TEXT,
    created_at    INTEGER NOT NULL DEFAULT (unixepoch()),
    updated_at    INTEGER NOT NULL DEFAULT (unixepoch())
);

-- Key/value, so new settings never need a schema change. value is JSON
CREATE TABLE IF NOT EXISTS preferences (
    key         TEXT PRIMARY KEY,          -- e.g. 'assistant.tone'
    value       TEXT NOT NULL CHECK (json_valid(value)),
    updated_at  INTEGER NOT NULL DEFAULT (unixepoch())
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS modules (
    key       TEXT PRIMARY KEY,
    enabled   INTEGER NOT NULL DEFAULT 0 CHECK (enabled IN (0, 1)),
    settings  TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(settings))
) WITHOUT ROWID;

INSERT OR IGNORE INTO modules (key) VALUES
    ('scheduling'), ('learning'), ('coding'), ('languages'),
    ('budgeting'), ('fitness'), ('routines'), ('personal_goals');

-- ---------- What Polaris knows and remembers ----------
CREATE TABLE IF NOT EXISTS memories (
    id            INTEGER PRIMARY KEY,
    kind          TEXT NOT NULL DEFAULT 'fact',   -- fact, preference, person, note, summary
    content       TEXT NOT NULL,
    importance    INTEGER NOT NULL DEFAULT 3 CHECK (importance BETWEEN 1 AND 5),
    confidence    REAL NOT NULL DEFAULT 0.9 CHECK (confidence BETWEEN 0 AND 1),
    source        TEXT NOT NULL DEFAULT 'user_said'
                  CHECK (source IN ('user_said', 'inferred', 'imported')),
    -- Points at the conversation, not the message, so archiving can't break it
    source_conversation_id INTEGER REFERENCES conversations(id) ON DELETE SET NULL,
    last_confirmed_at INTEGER,
    created_at    INTEGER NOT NULL DEFAULT (unixepoch()),
    expires_at    INTEGER,                        -- NULL = keep
    replaced_by   INTEGER REFERENCES memories(id) ON DELETE SET NULL
);
-- Only current memories are indexed
CREATE INDEX IF NOT EXISTS idx_memories_current
    ON memories (kind, importance DESC) WHERE replaced_by IS NULL;

-- Every time the user agreed with or corrected a memory
CREATE TABLE IF NOT EXISTS memory_confirmations (
    id               INTEGER PRIMARY KEY,
    memory_id        INTEGER NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    agreed           INTEGER NOT NULL CHECK (agreed IN (0, 1)),
    conversation_id  INTEGER REFERENCES conversations(id) ON DELETE SET NULL,
    created_at       INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX IF NOT EXISTS idx_confirmations_memory ON memory_confirmations (memory_id);
CREATE INDEX IF NOT EXISTS idx_confirmations_created ON memory_confirmations (created_at);

CREATE TABLE IF NOT EXISTS conversations (
    id          INTEGER PRIMARY KEY,
    started_at  INTEGER NOT NULL DEFAULT (unixepoch()),
    title       TEXT,
    summary     TEXT
);

CREATE TABLE IF NOT EXISTS messages (
    id               INTEGER PRIMARY KEY,
    conversation_id  INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role             TEXT NOT NULL CHECK (role IN ('user', 'polaris', 'system')),
    content          TEXT NOT NULL,
    created_at       INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages (conversation_id, id);

-- ---------- Goals, tasks, schedule, reminders ----------
CREATE TABLE IF NOT EXISTS goals (
    id            INTEGER PRIMARY KEY,
    title         TEXT NOT NULL,
    module_key    TEXT REFERENCES modules(key),
    status        TEXT NOT NULL DEFAULT 'active'
                  CHECK (status IN ('active', 'paused', 'done', 'dropped')),
    target_day    TEXT,
    created_at    INTEGER NOT NULL DEFAULT (unixepoch()),
    completed_at  INTEGER
);

CREATE TABLE IF NOT EXISTS tasks (
    id            INTEGER PRIMARY KEY,
    title         TEXT NOT NULL,
    notes         TEXT,
    goal_id       INTEGER REFERENCES goals(id) ON DELETE SET NULL,
    priority      INTEGER NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 4),  -- 1 = urgent
    status        TEXT NOT NULL DEFAULT 'open'
                  CHECK (status IN ('open', 'in_progress', 'done', 'cancelled')),
    due_at        INTEGER,
    updated_at    INTEGER NOT NULL DEFAULT (unixepoch()),
    created_at    INTEGER NOT NULL DEFAULT (unixepoch()),
    completed_at  INTEGER,
    CHECK ((status = 'done') = (completed_at IS NOT NULL))
);
-- Finished tasks drop out of this index, so "what's due" stays fast forever
CREATE INDEX IF NOT EXISTS idx_tasks_open ON tasks (due_at, priority) WHERE status IN ('open', 'in_progress');
CREATE INDEX IF NOT EXISTS idx_tasks_goal ON tasks (goal_id);

CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY,
    title       TEXT NOT NULL,
    starts_at   INTEGER NOT NULL,
    ends_at     INTEGER CHECK (ends_at >= starts_at),
    location    TEXT,
    repeat_rule TEXT,                      -- e.g. 'FREQ=WEEKLY;BYDAY=MO'
    status      TEXT NOT NULL DEFAULT 'scheduled'
                CHECK (status IN ('scheduled', 'tentative', 'cancelled', 'completed')),
    created_at  INTEGER NOT NULL DEFAULT (unixepoch()),
    updated_at  INTEGER NOT NULL DEFAULT (unixepoch())
);
-- Cancels or moves ONE date of a repeating event without touching the series
CREATE TABLE IF NOT EXISTS event_exceptions (
    event_id       INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    occurrence_at  INTEGER NOT NULL,
    cancelled      INTEGER NOT NULL DEFAULT 0 CHECK (cancelled IN (0, 1)),
    new_starts_at  INTEGER,
    PRIMARY KEY (event_id, occurrence_at)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_events_start ON events (starts_at);
CREATE INDEX IF NOT EXISTS idx_events_repeating ON events (id) WHERE repeat_rule IS NOT NULL;

CREATE TABLE IF NOT EXISTS reminders (
    id           INTEGER PRIMARY KEY,
    message      TEXT NOT NULL,
    remind_at    INTEGER NOT NULL,
    task_id      INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
    event_id     INTEGER REFERENCES events(id) ON DELETE CASCADE,
    delivered_at INTEGER,
    CHECK ((task_id IS NULL) + (event_id IS NULL) = 1)   -- exactly one owner
);
CREATE INDEX IF NOT EXISTS idx_reminders_pending ON reminders (remind_at) WHERE delivered_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_reminders_task ON reminders (task_id);
CREATE INDEX IF NOT EXISTS idx_reminders_event ON reminders (event_id);

-- Pending reminders, ignoring ones whose task or event is finished or cancelled
CREATE VIEW IF NOT EXISTS pending_reminders AS
SELECT r.* FROM reminders r
LEFT JOIN tasks t ON t.id = r.task_id
LEFT JOIN events e ON e.id = r.event_id
WHERE r.delivered_at IS NULL
  AND (t.status IN ('open', 'in_progress') OR e.status IN ('scheduled', 'tentative'));

-- ---------- Routines ----------
CREATE TABLE IF NOT EXISTS routines (
    id      INTEGER PRIMARY KEY,
    title   TEXT NOT NULL,
    days    INTEGER NOT NULL DEFAULT 127,  -- bit per weekday, Monday = 1 ... Sunday = 64
    time    TEXT,                          -- local 'HH:MM'
    active  INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS routine_log (
    routine_id  INTEGER NOT NULL REFERENCES routines(id) ON DELETE CASCADE,
    day         TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'done' CHECK (status IN ('done', 'skipped')),
    PRIMARY KEY (routine_id, day)
) WITHOUT ROWID;

-- ---------- Learning, coding, languages, fitness ----------
CREATE TABLE IF NOT EXISTS activity_log (
    id          INTEGER PRIMARY KEY,
    module_key  TEXT NOT NULL REFERENCES modules(key),
    subject     TEXT NOT NULL,             -- 'Python', 'Spanish', 'Running'
    goal_id     INTEGER REFERENCES goals(id) ON DELETE SET NULL,
    day         TEXT NOT NULL,
    minutes     INTEGER NOT NULL DEFAULT 0 CHECK (minutes >= 0),
    details     TEXT CHECK (details IS NULL OR json_valid(details)),  -- reps, distance, lesson
    created_at  INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX IF NOT EXISTS idx_activity_module_day ON activity_log (module_key, day);
CREATE INDEX IF NOT EXISTS idx_activity_goal ON activity_log (goal_id);

-- Running totals, kept automatically, so long-term charts never scan the full log
CREATE TABLE IF NOT EXISTS daily_totals (
    module_key  TEXT NOT NULL,
    subject     TEXT NOT NULL,
    day         TEXT NOT NULL,
    sessions    INTEGER NOT NULL,
    minutes     INTEGER NOT NULL,
    PRIMARY KEY (module_key, day, subject)
) WITHOUT ROWID;

-- Holds a row only while rows are being archived or restored (inside one transaction),
-- so moving old records does not change the totals
CREATE TABLE IF NOT EXISTS maintenance (
    id      INTEGER PRIMARY KEY CHECK (id = 1),
    active  INTEGER NOT NULL DEFAULT 1 CHECK (active = 1)
);

CREATE TRIGGER IF NOT EXISTS activity_added AFTER INSERT ON activity_log
WHEN NOT EXISTS (SELECT 1 FROM maintenance) BEGIN
    INSERT INTO daily_totals VALUES (new.module_key, new.subject, new.day, 1, new.minutes)
    ON CONFLICT (module_key, day, subject) DO UPDATE
    SET sessions = sessions + 1, minutes = minutes + excluded.minutes;
END;
CREATE TRIGGER IF NOT EXISTS activity_removed AFTER DELETE ON activity_log
WHEN NOT EXISTS (SELECT 1 FROM maintenance) BEGIN
    UPDATE daily_totals SET sessions = sessions - 1, minutes = minutes - old.minutes
    WHERE module_key = old.module_key AND day = old.day AND subject = old.subject;
    DELETE FROM daily_totals WHERE sessions = 0
    AND module_key = old.module_key AND day = old.day AND subject = old.subject;
END;
CREATE TRIGGER IF NOT EXISTS activity_changed AFTER UPDATE OF module_key, subject, day, minutes ON activity_log
WHEN NOT EXISTS (SELECT 1 FROM maintenance) BEGIN
    UPDATE daily_totals SET sessions = sessions - 1, minutes = minutes - old.minutes
    WHERE module_key = old.module_key AND day = old.day AND subject = old.subject;
    INSERT INTO daily_totals VALUES (new.module_key, new.subject, new.day, 1, new.minutes)
    ON CONFLICT (module_key, day, subject) DO UPDATE
    SET sessions = sessions + 1, minutes = minutes + excluded.minutes;
    DELETE FROM daily_totals WHERE sessions = 0
    AND module_key = old.module_key AND day = old.day AND subject = old.subject;
END;

-- ---------- Budgeting ----------
CREATE TABLE IF NOT EXISTS transactions (
    id            INTEGER PRIMARY KEY,
    day           TEXT NOT NULL,
    amount_cents  INTEGER NOT NULL,        -- negative = spending
    category      TEXT NOT NULL DEFAULT 'other',
    note          TEXT
);
CREATE INDEX IF NOT EXISTS idx_transactions_day ON transactions (day, category, amount_cents);

CREATE TABLE IF NOT EXISTS budgets (
    category       TEXT PRIMARY KEY,
    monthly_cents  INTEGER NOT NULL CHECK (monthly_cents >= 0)
) WITHOUT ROWID;

-- ---------- Search (so Polaris can recall things instantly) ----------
CREATE VIRTUAL TABLE IF NOT EXISTS memories_search USING fts5(content, content='memories', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
    INSERT INTO memories_search (rowid, content) VALUES (new.id, new.content);
END;
CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
    INSERT INTO memories_search (memories_search, rowid, content) VALUES ('delete', old.id, old.content);
END;
CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE OF content ON memories BEGIN
    INSERT INTO memories_search (memories_search, rowid, content) VALUES ('delete', old.id, old.content);
    INSERT INTO memories_search (rowid, content) VALUES (new.id, new.content);
END;

CREATE VIRTUAL TABLE IF NOT EXISTS messages_search USING fts5(content, content='messages', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
    INSERT INTO messages_search (rowid, content) VALUES (new.id, new.content);
END;
CREATE TRIGGER IF NOT EXISTS messages_ad AFTER DELETE ON messages BEGIN
    INSERT INTO messages_search (messages_search, rowid, content) VALUES ('delete', old.id, old.content);
END;
CREATE TRIGGER IF NOT EXISTS messages_au AFTER UPDATE OF content ON messages BEGIN
    INSERT INTO messages_search (messages_search, rowid, content) VALUES ('delete', old.id, old.content);
    INSERT INTO messages_search (rowid, content) VALUES (new.id, new.content);
END;

-- ---------- Archive: old records, compressed but recoverable ----------
CREATE TABLE IF NOT EXISTS archive (
    id         INTEGER PRIMARY KEY,
    kind       TEXT NOT NULL CHECK (kind IN ('messages', 'activity_log', 'routine_log')),
    period     TEXT NOT NULL,      -- conversation id, or month 'YYYY-MM'
    row_count  INTEGER NOT NULL,
    data       BLOB NOT NULL,      -- zlib-compressed JSON
    UNIQUE (kind, period)
);
-- "Forget this conversation" must also remove its archived copy
CREATE TRIGGER IF NOT EXISTS conversation_forgotten AFTER DELETE ON conversations BEGIN
    DELETE FROM archive WHERE kind = 'messages' AND period = CAST(old.id AS TEXT);
END;

-- Titles and summaries stay searchable after the messages are archived
CREATE VIRTUAL TABLE IF NOT EXISTS conversations_search
    USING fts5(title, summary, content='conversations', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS conversations_ai AFTER INSERT ON conversations BEGIN
    INSERT INTO conversations_search (rowid, title, summary) VALUES (new.id, new.title, new.summary);
END;
CREATE TRIGGER IF NOT EXISTS conversations_ad AFTER DELETE ON conversations BEGIN
    INSERT INTO conversations_search (conversations_search, rowid, title, summary)
    VALUES ('delete', old.id, old.title, old.summary);
END;
CREATE TRIGGER IF NOT EXISTS conversations_au AFTER UPDATE OF title, summary ON conversations BEGIN
    INSERT INTO conversations_search (conversations_search, rowid, title, summary)
    VALUES ('delete', old.id, old.title, old.summary);
    INSERT INTO conversations_search (rowid, title, summary) VALUES (new.id, new.title, new.summary);
END;

-- ---------- Keep updated_at honest ----------
CREATE TRIGGER IF NOT EXISTS profile_touched AFTER UPDATE ON profile
WHEN new.updated_at = old.updated_at BEGIN
    UPDATE profile SET updated_at = unixepoch() WHERE id = new.id;
END;
CREATE TRIGGER IF NOT EXISTS tasks_touched AFTER UPDATE ON tasks
WHEN new.updated_at = old.updated_at BEGIN
    UPDATE tasks SET updated_at = unixepoch() WHERE id = new.id;
END;
CREATE TRIGGER IF NOT EXISTS events_touched AFTER UPDATE ON events
WHEN new.updated_at = old.updated_at BEGIN
    UPDATE events SET updated_at = unixepoch() WHERE id = new.id;
END;

INSERT OR IGNORE INTO schema_version (version) VALUES (2);