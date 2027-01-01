# Imports
import json
import sqlite3
import time
import zlib
from pathlib import Path


# Project paths and database settings
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "data" / "database" / "polaris.db"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")

SCHEMA_VERSION = 2
DAY = 86400

# Upgrade steps: {old version: SQL that turns it into the next version}
# When you change the schema: update schema.sql, add a step here, raise SCHEMA_VERSION
MIGRATIONS = {}

# Historical retention settings
KEEP_MESSAGES_DAYS = 365
KEEP_LOG_DAYS = 730
KEEP_DELIVERED_REMINDERS_DAYS = 90

# Only these tables can be archived or restored
ARCHIVE_TABLES = {"messages", "activity_log", "routine_log"}


# ---------- Connections ----------

def _open_connection(db_path):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    db = sqlite3.connect(db_path, timeout=10)
    db.row_factory = sqlite3.Row

    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA synchronous = NORMAL")

    return db


# Returns the schema version, or None if there is no version table
def _read_version(db):
    version_table = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'schema_version'"
    ).fetchone()

    if not version_table:
        return None

    return db.execute("SELECT MAX(version) FROM schema_version").fetchone()[0]


# Opens an initialized database
def connect(db_path=DATABASE_PATH):
    db = _open_connection(db_path)

    try:
        version = _read_version(db)

        if version is None:
            raise RuntimeError("Database has not been initialized.")

        if version != SCHEMA_VERSION:
            raise RuntimeError(
                f"Database version {version} does not match expected version "
                f"{SCHEMA_VERSION}. Run initialize_database() first."
            )

        return db

    except Exception:
        db.close()
        raise


# ---------- Migrations ----------

def _migrate(db, db_path, version):
    if version > SCHEMA_VERSION:
        raise RuntimeError("This database was made by a newer version of P.O.L.A.R.I.S.")

    missing = [v for v in range(version, SCHEMA_VERSION) if v not in MIGRATIONS]

    if missing:
        raise RuntimeError(f"No migration from version {missing[0]}.")

    # Keep a copy of the untouched database before changing anything
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup(db, Path(db_path).with_name(f"{Path(db_path).stem}-v{version}-{stamp}.db"))

    # Lets a migration rebuild a table without cascading deletes
    db.execute("PRAGMA foreign_keys = OFF")

    # Each step fully succeeds or is rolled back
    for step in range(version, SCHEMA_VERSION):
        db.executescript("BEGIN IMMEDIATE;\n" + MIGRATIONS[step])

        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise RuntimeError(f"Migration from version {step} broke a foreign key.")

        db.execute("INSERT INTO schema_version (version) VALUES (?)", (step + 1,))
        db.commit()


# ---------- Initialization ----------

# Creates a new database, or upgrades an older one. Run once at startup
def initialize_database(db_path=DATABASE_PATH):
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Database schema not found: {SCHEMA_PATH}")

    db = _open_connection(db_path)

    try:
        version = _read_version(db)

        if version is not None:
            if version != SCHEMA_VERSION:
                _migrate(db, db_path, version)
            return

        # Never mistake an existing unversioned database for a new one.
        existing_tables = db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()

        if existing_tables:
            raise RuntimeError(
                "Database contains existing tables but has no schema version. "
                "Manual inspection is required."
            )

        # Configure storage before creating tables.
        db.execute("PRAGMA auto_vacuum = INCREMENTAL")
        db.execute("PRAGMA journal_mode = WAL")

        schema = SCHEMA_PATH.read_text(encoding="utf-8")

        # Apply the entire schema as one transaction.
        db.executescript("BEGIN IMMEDIATE;\n" + schema + "\nCOMMIT;")

        version = _read_version(db)

        if version != SCHEMA_VERSION:
            raise RuntimeError(f"Schema initialized with unexpected version: {version}")

    except Exception:
        if db.in_transaction:
            db.rollback()
        raise

    finally:
        db.close()


# ---------- Preferences ----------

def set_preference(db, key, value):
    with db:
        db.execute(
            """
            INSERT INTO preferences (key, value)
            VALUES (?, ?)
            ON CONFLICT (key)
            DO UPDATE SET
                value = excluded.value,
                updated_at = unixepoch()
            """,
            (key, json.dumps(value, allow_nan=False)),
        )


def get_preference(db, key, default=None):
    row = db.execute("SELECT value FROM preferences WHERE key = ?", (key,)).fetchone()

    return json.loads(row["value"]) if row else default


# ---------- Memories ----------

def remember(db, content, kind="fact", importance=3, source="user_said", conversation_id=None):
    confidence = 0.5 if source == "inferred" else 0.9

    with db:
        cursor = db.execute(
            """
            INSERT INTO memories (
                content, kind, importance, source, confidence, source_conversation_id
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (content, kind, importance, source, confidence, conversation_id),
        )

    return cursor.lastrowid


def confirm_memory(db, memory_id, agreed, conversation_id=None):
    with db:
        db.execute(
            "INSERT INTO memory_confirmations (memory_id, agreed, conversation_id) "
            "VALUES (?, ?, ?)",
            (memory_id, int(agreed), conversation_id),
        )

        if agreed:
            db.execute(
                """
                UPDATE memories
                SET confidence = confidence + (1 - confidence) * 0.5,
                    last_confirmed_at = unixepoch()
                WHERE id = ?
                """,
                (memory_id,),
            )
        else:
            db.execute(
                "UPDATE memories SET confidence = confidence * 0.5 WHERE id = ?",
                (memory_id,),
            )


def recall(db, words, limit=5):
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("Search limit must be a positive integer.")

    query = " OR ".join('"' + word.replace('"', '""') + '"' for word in words.split())

    if not query:
        return []

    return db.execute(
        """
        SELECT m.*
        FROM memories_search
        JOIN memories m
            ON m.id = memories_search.rowid
        WHERE memories_search MATCH ?
          AND m.replaced_by IS NULL
          AND m.confidence >= 0.3
          AND (m.expires_at IS NULL OR m.expires_at > unixepoch())
        ORDER BY rank
        LIMIT ?
        """,
        (query, limit),
    ).fetchall()


# ---------- Archiving ----------

def _pack(db, kind, period, rows):
    if kind not in ARCHIVE_TABLES:
        raise ValueError("Unsupported archive type.")

    old = db.execute(
        "SELECT data FROM archive WHERE kind = ? AND period = ?", (kind, period)
    ).fetchone()

    items = json.loads(zlib.decompress(old["data"])) if old else []
    items.extend(dict(row) for row in rows)

    data = zlib.compress(json.dumps(items, separators=(",", ":")).encode("utf-8"), level=9)

    db.execute(
        """
        INSERT INTO archive (kind, period, row_count, data)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (kind, period)
        DO UPDATE SET
            row_count = excluded.row_count,
            data = excluded.data
        """,
        (kind, period, len(items), data),
    )


# ---------- Maintenance ----------

def maintain(db, now=None):
    now = int(time.time() if now is None else now)

    log_cutoff = time.strftime("%Y-%m-01", time.localtime(now - KEEP_LOG_DAYS * DAY))

    with db:
        # Mark this transaction as maintenance.
        db.execute("INSERT INTO maintenance (id, active) VALUES (1, 1)")

        # Archive old conversations.
        old_chats = db.execute(
            "SELECT conversation_id FROM messages GROUP BY conversation_id "
            "HAVING MAX(created_at) < ?",
            (now - KEEP_MESSAGES_DAYS * DAY,),
        ).fetchall()

        for (chat_id,) in old_chats:
            rows = db.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id", (chat_id,)
            ).fetchall()

            if not rows:
                continue

            db.execute(
                "UPDATE conversations SET summary = ? WHERE id = ? AND summary IS NULL",
                (rows[0]["content"][:200], chat_id),
            )

            _pack(db, "messages", str(chat_id), rows)

            db.execute("DELETE FROM messages WHERE conversation_id = ?", (chat_id,))

        # Archive older activity and routine records.
        for table in ("activity_log", "routine_log"):
            months = db.execute(
                f"SELECT DISTINCT substr(day, 1, 7) FROM {table} WHERE day < ?",
                (log_cutoff,),
            ).fetchall()

            for (month,) in months:
                span = (month + "-01", month + "-31")

                rows = db.execute(
                    f"SELECT * FROM {table} WHERE day BETWEEN ? AND ?", span
                ).fetchall()

                if rows:
                    _pack(db, table, month, rows)
                    db.execute(f"DELETE FROM {table} WHERE day BETWEEN ? AND ?", span)

        # Remove expired records.
        db.execute(
            "DELETE FROM reminders WHERE delivered_at IS NOT NULL AND delivered_at < ?",
            (now - KEEP_DELIVERED_REMINDERS_DAYS * DAY,),
        )

        db.execute(
            "DELETE FROM memories WHERE expires_at IS NOT NULL AND expires_at < ?", (now,)
        )

        # End maintenance mode.
        db.execute("DELETE FROM maintenance WHERE id = 1")

    # Reclaim free pages. executescript runs it to completion; execute frees only one
    db.executescript("PRAGMA incremental_vacuum;")


# ---------- Restoration ----------

def restore(db, kind, period):
    if kind not in ARCHIVE_TABLES:
        raise ValueError("Unsupported archive type.")

    with db:
        db.execute("INSERT INTO maintenance (id, active) VALUES (1, 1)")

        entry = db.execute(
            "SELECT data FROM archive WHERE kind = ? AND period = ?", (kind, period)
        ).fetchone()

        if entry:
            for row in json.loads(zlib.decompress(entry["data"])):
                if (
                    kind == "activity_log"
                    and row.get("goal_id")
                    and not db.execute(
                        "SELECT 1 FROM goals WHERE id = ?", (row["goal_id"],)
                    ).fetchone()
                ):
                    row["goal_id"] = None

                if (
                    kind == "routine_log"
                    and not db.execute(
                        "SELECT 1 FROM routines WHERE id = ?", (row["routine_id"],)
                    ).fetchone()
                ):
                    continue

                # Allocate fresh IDs to avoid primary-key collisions.
                if kind in ("messages", "activity_log"):
                    row.pop("id", None)

                columns = list(row)
                placeholders = ", ".join("?" for _ in columns)
                column_names = ", ".join(columns)

                # A routine day logged again since archiving keeps the newer entry
                verb = "INSERT OR IGNORE" if kind == "routine_log" else "INSERT"

                db.execute(
                    f"{verb} INTO {kind} ({column_names}) VALUES ({placeholders})",
                    [row[column] for column in columns],
                )

            db.execute("DELETE FROM archive WHERE kind = ? AND period = ?", (kind, period))

        db.execute("DELETE FROM maintenance WHERE id = 1")


# ---------- Backups ----------

def backup(db, target_path):
    target_path = Path(target_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    active = Path(db.execute("PRAGMA database_list").fetchone()["file"]).resolve()

    if target_path.resolve() == active:
        raise ValueError("Backup destination cannot be the active database.")

    target = sqlite3.connect(target_path)

    try:
        db.backup(target)
    finally:
        target.close()


# ---------- Closing ----------

def close(db):
    try:
        db.execute("PRAGMA optimize")
    finally:
        db.close()