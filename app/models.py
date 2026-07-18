"""Database models and helpers – all SQLite, created programmatically."""

import sqlite3
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


# ---------------------------------------------------------------------------
# User wrapper for Flask-Login
# ---------------------------------------------------------------------------

class User(UserMixin):
    """Lightweight user object compatible with Flask-Login."""

    def __init__(self, row: dict):
        self.id = row["id"]
        self.username = row["username"]
        self.email = row["email"]
        self.role = row["role"]  # admin | staff | user
        self.status = row["status"]  # active | pending | blacklisted
        self.full_name = row.get("full_name", "")
        self.phone = row.get("phone", "")
        self.created_at = row.get("created_at", "")


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------

def get_db(db_path: str) -> sqlite3.Connection:
    """Return a connection with row_factory set."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_user_by_id(db_path: str, user_id: int):
    """Load a user by primary key (used by Flask-Login's user_loader)."""
    conn = get_db(db_path)
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    if row:
        return User(dict(row))
    return None


# ---------------------------------------------------------------------------
# Schema creation & seed
# ---------------------------------------------------------------------------

def db_init(db_path: str):
    """Create all tables and seed the admin user if not present."""
    conn = get_db(db_path)
    cur = conn.cursor()

    # --- Users table (all roles share this table) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    NOT NULL UNIQUE,
            email       TEXT    NOT NULL UNIQUE,
            password    TEXT    NOT NULL,
            role        TEXT    NOT NULL CHECK(role IN ('admin','staff','user')),
            status      TEXT    NOT NULL DEFAULT 'active' CHECK(status IN ('active','pending','blacklisted')),
            full_name   TEXT    DEFAULT '',
            phone       TEXT    DEFAULT '',
            bio         TEXT    DEFAULT '',
            experience  TEXT    DEFAULT '',
            created_at  TEXT    DEFAULT (datetime('now'))
        )
    """)

    # --- Treks table ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS treks (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    NOT NULL,
            location        TEXT    NOT NULL,
            difficulty      TEXT    NOT NULL CHECK(difficulty IN ('Easy','Moderate','Hard')),
            duration_days   INTEGER NOT NULL,
            total_slots     INTEGER NOT NULL,
            available_slots INTEGER NOT NULL,
            assigned_staff_id INTEGER,
            status          TEXT    NOT NULL DEFAULT 'Pending'
                            CHECK(status IN ('Pending','Approved','Open','Closed','Completed')),
            start_date      TEXT,
            end_date        TEXT,
            description     TEXT    DEFAULT '',
            image_url       TEXT    DEFAULT '',
            price           REAL   DEFAULT 0,
            created_at      TEXT   DEFAULT (datetime('now')),
            FOREIGN KEY (assigned_staff_id) REFERENCES users(id) ON DELETE SET NULL,
            CHECK (available_slots >= 0 AND available_slots <= total_slots)
        )
    """)

    # --- Bookings table ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            trek_id     INTEGER NOT NULL,
            booking_date TEXT   DEFAULT (datetime('now')),
            status      TEXT    NOT NULL DEFAULT 'Booked'
                        CHECK(status IN ('Booked','Cancelled','Completed')),
            num_people  INTEGER DEFAULT 1 CHECK(num_people >= 1),
            notes       TEXT    DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (trek_id) REFERENCES treks(id) ON DELETE CASCADE
        )
    """)

    # --- Seed admin (username: admin / password: admin123) ---
    existing = cur.execute("SELECT id FROM users WHERE role = 'admin'").fetchone()
    if not existing:
        cur.execute(
            """INSERT INTO users (username, email, password, role, status, full_name)
               VALUES (?, ?, ?, 'admin', 'active', 'System Admin')""",
            ("admin", "admin@trekbuddy.com", generate_password_hash("admin123")),
        )

    # --- Search indexes (support name/ID search from context.txt) ---
    cur.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_treks_name ON treks(name)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_treks_location ON treks(location)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_bookings_trek ON bookings(trek_id)")

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

def authenticate_user(db_path: str, username: str, password: str):
    """Return a User if credentials are valid, else None."""
    conn = get_db(db_path)
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    if row and check_password_hash(row["password"], password):
        return User(dict(row))
    return None


def register_user(db_path: str, username: str, email: str, password: str,
                   role: str, full_name: str = "", phone: str = "",
                   experience: str = ""):
    """Insert a new user. Staff start with status='pending'."""
    status = "pending" if role == "staff" else "active"
    pw_hash = generate_password_hash(password)
    conn = get_db(db_path)
    try:
        conn.execute(
            """INSERT INTO users (username, email, password, role, status, full_name, phone, experience)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (username, email, pw_hash, role, status, full_name, phone, experience),
        )
        conn.commit()
        return True, "Registration successful."
    except sqlite3.IntegrityError as exc:
        msg = str(exc).lower()
        if "username" in msg:
            return False, "Username already taken."
        if "email" in msg:
            return False, "Email already registered."
        return False, "Registration failed. Please try a different username or email."
    finally:
        conn.close()
