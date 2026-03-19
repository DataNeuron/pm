import hashlib
import secrets
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "kanban.db"

DEFAULT_COLUMNS = ["Backlog", "Discovery", "In Progress", "Review", "Done"]

PRIORITY_LEVELS = ["P0", "P1", "P2", "P3"]

DEFAULT_LABELS = [
    ("Bug", "#e53e3e"),
    ("Feature", "#3182ce"),
    ("Enhancement", "#38a169"),
    ("Documentation", "#d69e2e"),
    ("Design", "#805ad5"),
    ("Research", "#dd6b20"),
]

CARD_ICONS = [
    "clipboard", "bug", "star", "bolt", "flag",
    "rocket", "target", "gear", "chat", "doc",
    "chart", "lock", "globe", "user", "calendar",
    "check", "warning", "info", "heart", "fire",
]


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str, salt: str = "") -> str:
    return hashlib.sha256((salt + password).encode()).hexdigest()


def generate_salt() -> str:
    return secrets.token_hex(16)


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL DEFAULT '',
            display_name TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS boards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name TEXT NOT NULL DEFAULT 'My Board',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS columns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            board_id INTEGER NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            position INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS labels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            board_id INTEGER NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            color TEXT NOT NULL DEFAULT '#888888'
        );
        CREATE TABLE IF NOT EXISTS cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            column_id INTEGER NOT NULL REFERENCES columns(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '',
            position INTEGER NOT NULL,
            icon TEXT NOT NULL DEFAULT '',
            priority TEXT NOT NULL DEFAULT '',
            due_date TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS card_labels (
            card_id INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
            label_id INTEGER NOT NULL REFERENCES labels(id) ON DELETE CASCADE,
            PRIMARY KEY (card_id, label_id)
        );
    """)

    # Migrate existing databases: add new columns if missing
    _migrate(conn)

    # Seed default user if not exists
    existing = conn.execute("SELECT id FROM users WHERE username = ?", ("user",)).fetchone()
    if not existing:
        salt = generate_salt()
        conn.execute(
            "INSERT INTO users (username, password_hash, salt, display_name) VALUES (?, ?, ?, ?)",
            ("user", hash_password("password", salt), salt, "Demo User"),
        )
        conn.commit()
        user_id = conn.execute("SELECT id FROM users WHERE username = ?", ("user",)).fetchone()["id"]
        _create_default_board(conn, user_id)

    conn.close()


def _migrate(conn: sqlite3.Connection):
    """Add columns that may be missing from older databases."""
    cursor = conn.execute("PRAGMA table_info(users)")
    user_cols = {row["name"] for row in cursor.fetchall()}
    if "salt" not in user_cols:
        conn.execute("ALTER TABLE users ADD COLUMN salt TEXT NOT NULL DEFAULT ''")
    if "display_name" not in user_cols:
        conn.execute("ALTER TABLE users ADD COLUMN display_name TEXT NOT NULL DEFAULT ''")
    if "created_at" not in user_cols:
        conn.execute("ALTER TABLE users ADD COLUMN created_at TEXT NOT NULL DEFAULT ''")

    cursor = conn.execute("PRAGMA table_info(cards)")
    card_cols = {row["name"] for row in cursor.fetchall()}
    if "icon" not in card_cols:
        conn.execute("ALTER TABLE cards ADD COLUMN icon TEXT NOT NULL DEFAULT ''")
    if "priority" not in card_cols:
        conn.execute("ALTER TABLE cards ADD COLUMN priority TEXT NOT NULL DEFAULT ''")
    if "due_date" not in card_cols:
        conn.execute("ALTER TABLE cards ADD COLUMN due_date TEXT NOT NULL DEFAULT ''")
    if "created_at" not in card_cols:
        conn.execute("ALTER TABLE cards ADD COLUMN created_at TEXT NOT NULL DEFAULT ''")

    cursor = conn.execute("PRAGMA table_info(boards)")
    board_cols = {row["name"] for row in cursor.fetchall()}
    if "created_at" not in board_cols:
        conn.execute("ALTER TABLE boards ADD COLUMN created_at TEXT NOT NULL DEFAULT ''")

    conn.commit()


def _create_default_board(conn: sqlite3.Connection, user_id: int) -> int:
    conn.execute("INSERT INTO boards (user_id, name) VALUES (?, ?)", (user_id, "My Board"))
    conn.commit()
    board_id = conn.execute(
        "SELECT id FROM boards WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user_id,)
    ).fetchone()["id"]
    for i, title in enumerate(DEFAULT_COLUMNS):
        conn.execute(
            "INSERT INTO columns (board_id, title, position) VALUES (?, ?, ?)",
            (board_id, title, i),
        )
    for name, color in DEFAULT_LABELS:
        conn.execute(
            "INSERT INTO labels (board_id, name, color) VALUES (?, ?, ?)",
            (board_id, name, color),
        )
    conn.commit()
    return board_id
