"""Database layer for the Conference Hall Reservation System.

SQLite via the standard library. All SQL lives here; the UI talks to
this class through plain methods returning tuples/dicts.

Schema (v2 adds ``halls.location``/``halls.description`` and
``reservations.start_time``; older databases are migrated in place):

    accounts      id, username, password (PBKDF2 hash), is_admin
    halls         id, name, capacity, price_per_hour, location, description
    reservations  id, user_id, hall_id, date, start_time, duration, status
    transactions  id, user_id, reservation_id, amount, date
"""

import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import datetime

_HASH_PREFIX = "pbkdf2_sha256"
_ITERATIONS = 260_000
OPEN_HOUR = 8    # halls open at 08:00
CLOSE_HOUR = 22  # bookings must end by 22:00


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return f"{_HASH_PREFIX}${_ITERATIONS}${salt.hex()}${digest.hex()}"


def _check_password(stored: str, password: str) -> bool:
    if not stored.startswith(_HASH_PREFIX + "$"):
        return False  # legacy plaintext handled by caller
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate.hex(), digest_hex)


def _to_minutes(hhmm: str) -> int:
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def overlaps(a_start: int, a_duration: int, b_start: int, b_duration: int) -> bool:
    """True when [a_start, a_start+a_duration) intersects the b interval."""
    return a_start < b_start + b_duration * 60 and b_start < a_start + a_duration * 60


class DatabaseManager:
    def __init__(self, db_path: str = "database.db"):
        self.db_path = db_path
        self._create_tables()
        self._migrate()
        self._seed_if_empty()

    # -- plumbing ---------------------------------------------------------
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _columns(self, conn, table: str) -> set:
        return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}

    def _create_tables(self):
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    is_admin BOOLEAN DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS halls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    capacity INTEGER NOT NULL,
                    price_per_hour REAL NOT NULL,
                    location TEXT NOT NULL DEFAULT '',
                    description TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS reservations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    hall_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    start_time TEXT NOT NULL DEFAULT '09:00',
                    duration INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Confirmed',
                    FOREIGN KEY(user_id) REFERENCES accounts(id),
                    FOREIGN KEY(hall_id) REFERENCES halls(id)
                );
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    reservation_id INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    date TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES accounts(id),
                    FOREIGN KEY(reservation_id) REFERENCES reservations(id)
                );
                """
            )

    def _migrate(self):
        """Add v2 columns to databases created by the original version."""
        with self._connect() as conn:
            hall_cols = self._columns(conn, "halls")
            if "location" not in hall_cols:
                conn.execute("ALTER TABLE halls ADD COLUMN location TEXT NOT NULL DEFAULT ''")
            if "description" not in hall_cols:
                conn.execute("ALTER TABLE halls ADD COLUMN description TEXT NOT NULL DEFAULT ''")
            res_cols = self._columns(conn, "reservations")
            if "start_time" not in res_cols:
                conn.execute(
                    "ALTER TABLE reservations ADD COLUMN start_time TEXT NOT NULL DEFAULT '09:00'"
                )

    def _seed_if_empty(self):
        """First-run sample data so the app is explorable immediately."""
        with self._connect() as conn:
            if conn.execute("SELECT COUNT(*) FROM halls").fetchone()[0]:
                return
            conn.executemany(
                "INSERT INTO halls (name, capacity, price_per_hour, location, description)"
                " VALUES (?, ?, ?, ?, ?)",
                [
                    ("Grand Ballroom", 320, 85, "Main building · Ground floor",
                     "High ceilings, stage and banquet seating. Built for ceremonies and large conferences."),
                    ("Sapphire Hall", 140, 45, "Main building · Second floor",
                     "Day-lit meeting hall with presentation screen and video-conference setup."),
                    ("Cedar Room", 60, 25, "Annex · First floor",
                     "A quiet boardroom for seminars, interviews and small workshops."),
                ],
            )
            if conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 0:
                conn.executemany(
                    "INSERT INTO accounts (username, password, is_admin) VALUES (?, ?, ?)",
                    [
                        ("admin", _hash_password("Admin@123"), 1),
                        ("demo", _hash_password("Demo@123"), 0),
                    ],
                )

    # -- accounts ---------------------------------------------------------
    def add_account(self, username: str, password: str, is_admin: bool = False) -> bool:
        try:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO accounts (username, password, is_admin) VALUES (?, ?, ?)",
                    (username, _hash_password(password), int(is_admin)),
                )
            return True
        except sqlite3.IntegrityError:
            return False

    def get_account(self, username: str):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, username, password, is_admin FROM accounts WHERE username = ?",
                (username,),
            ).fetchone()
        return tuple(row) if row else None

    def verify_login(self, username: str, password: str, admin_only: bool = False):
        """Return the account row on success, else None.

        Legacy plaintext passwords still verify once and are immediately
        re-stored as PBKDF2 hashes.
        """
        account = self.get_account(username)
        if not account:
            return None
        _, _, stored, is_admin = account
        if stored.startswith(_HASH_PREFIX + "$"):
            ok = _check_password(stored, password)
        else:  # pre-hash database from the original version
            ok = hmac.compare_digest(stored, password)
            if ok:
                with self._connect() as conn:
                    conn.execute(
                        "UPDATE accounts SET password = ? WHERE id = ?",
                        (_hash_password(password), account[0]),
                    )
        if not ok or (admin_only and not is_admin):
            return None
        return account

    # -- halls ------------------------------------------------------------
    def add_hall(self, name, capacity, price, location="", description="") -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO halls (name, capacity, price_per_hour, location, description)"
                " VALUES (?, ?, ?, ?, ?)",
                (name, capacity, price, location, description),
            )
            return cur.lastrowid

    def get_halls(self):
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, name, capacity, price_per_hour, location, description"
                " FROM halls ORDER BY name"
            ).fetchall()
        return [tuple(r) for r in rows]

    def get_hall(self, hall_id: int):
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM halls WHERE id = ?", (hall_id,)).fetchone()
        return tuple(row) if row else None

    def update_hall(self, hall_id, name, capacity, price, location="", description=""):
        with self._connect() as conn:
            conn.execute(
                "UPDATE halls SET name = ?, capacity = ?, price_per_hour = ?,"
                " location = ?, description = ? WHERE id = ?",
                (name, capacity, price, location, description, hall_id),
            )

    def delete_hall(self, hall_id: int):
        """Delete unless upcoming confirmed bookings depend on the hall.

        Returns (ok, message).
        """
        today = datetime.now().strftime("%Y-%m-%d")
        with self._connect() as conn:
            upcoming = conn.execute(
                "SELECT COUNT(*) FROM reservations WHERE hall_id = ?"
                " AND status = 'Confirmed' AND date >= ?",
                (hall_id, today),
            ).fetchone()[0]
            if upcoming:
                return False, (
                    f"This hall still has {upcoming} upcoming booking(s). "
                    "Cancel or reschedule them before deleting the hall."
                )
            conn.execute("DELETE FROM reservations WHERE hall_id = ?", (hall_id,))
            conn.execute("DELETE FROM halls WHERE id = ?", (hall_id,))
        return True, "Hall deleted."

    # -- reservations -----------------------------------------------------
    def _conflict(self, conn, hall_id, date, start_time, duration, exclude_id=None):
        """Return the existing booking row that overlaps, or None."""
        start = _to_minutes(start_time)
        query = (
            "SELECT id, start_time, duration FROM reservations"
            " WHERE hall_id = ? AND date = ? AND status = 'Confirmed'"
        )
        params = [hall_id, date]
        if exclude_id is not None:
            query += " AND id != ?"
            params.append(exclude_id)
        for row in conn.execute(query, params):
            if overlaps(start, duration, _to_minutes(row["start_time"]), row["duration"]):
                return row
        return None

    @staticmethod
    def _validate_slot(date: str, start_time: str, duration: int):
        """Return an error message, or None when the slot is bookable."""
        try:
            day = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            return "Please choose a valid date."
        if day < datetime.now().date():
            return "That date has already passed — choose today or later."
        try:
            start = _to_minutes(start_time)
        except (ValueError, IndexError):
            return "Please choose a start time."
        end = start + duration * 60
        if start < OPEN_HOUR * 60 or end > CLOSE_HOUR * 60:
            return f"Halls are open {OPEN_HOUR:02d}:00–{CLOSE_HOUR:02d}:00. Shorten the booking or pick an earlier start."
        return None

    def add_reservation(self, user_id, hall_id, date, start_time, duration, status="Confirmed"):
        """Returns (reservation_id, error). One of the two is None."""
        error = self._validate_slot(date, start_time, duration)
        if error:
            return None, error
        with self._connect() as conn:
            if self._conflict(conn, hall_id, date, start_time, duration):
                return None, (
                    "That hall is already booked for part of this time on the chosen date. "
                    "Pick another start time or duration."
                )
            cur = conn.execute(
                "INSERT INTO reservations (user_id, hall_id, date, start_time, duration, status)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, hall_id, date, start_time, duration, status),
            )
            return cur.lastrowid, None

    def get_reservations_by_user(self, user_id: int):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT r.id, h.name, r.date, r.start_time, r.duration, r.status,
                       h.price_per_hour
                FROM reservations r JOIN halls h ON r.hall_id = h.id
                WHERE r.user_id = ? ORDER BY r.date, r.start_time
                """,
                (user_id,),
            ).fetchall()
        return [
            (r["id"], r["name"], r["date"], r["start_time"], r["duration"],
             r["status"], r["duration"] * r["price_per_hour"])
            for r in rows
        ]

    def get_all_reservations(self):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT r.id, a.username, h.name, r.date, r.start_time, r.duration,
                       r.status, h.price_per_hour
                FROM reservations r
                JOIN accounts a ON r.user_id = a.id
                JOIN halls h ON r.hall_id = h.id
                ORDER BY r.date DESC, r.start_time
                """
            ).fetchall()
        return [
            (r["id"], r["username"], r["name"], r["date"], r["start_time"],
             r["duration"], r["status"], r["duration"] * r["price_per_hour"])
            for r in rows
        ]

    def get_booked_slots(self, hall_id: int, date: str):
        """Confirmed bookings for one hall on one day: (start_time, duration)."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT start_time, duration FROM reservations"
                " WHERE hall_id = ? AND date = ? AND status = 'Confirmed'"
                " ORDER BY start_time",
                (hall_id, date),
            ).fetchall()
        return [(r["start_time"], r["duration"]) for r in rows]

    def update_reservation(self, res_id: int, date: str, start_time: str, duration: int):
        """Reschedule. Returns (ok, error)."""
        error = self._validate_slot(date, start_time, duration)
        if error:
            return False, error
        with self._connect() as conn:
            row = conn.execute(
                "SELECT hall_id FROM reservations WHERE id = ?", (res_id,)
            ).fetchone()
            if row is None:
                return False, "That reservation no longer exists."
            if self._conflict(conn, row["hall_id"], date, start_time, duration, exclude_id=res_id):
                return False, (
                    "That hall is already booked for part of this time on the chosen date."
                )
            conn.execute(
                "UPDATE reservations SET date = ?, start_time = ?, duration = ? WHERE id = ?",
                (date, start_time, duration, res_id),
            )
        return True, None

    def cancel_reservation(self, res_id: int):
        with self._connect() as conn:
            conn.execute(
                "UPDATE reservations SET status = 'Canceled' WHERE id = ?", (res_id,)
            )

    def delete_reservation(self, res_id: int):
        with self._connect() as conn:
            conn.execute("DELETE FROM transactions WHERE reservation_id = ?", (res_id,))
            conn.execute("DELETE FROM reservations WHERE id = ?", (res_id,))

    # -- transactions -----------------------------------------------------
    def add_transaction(self, user_id: int, reservation_id: int, amount: float) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO transactions (user_id, reservation_id, amount, date)"
                " VALUES (?, ?, ?, ?)",
                (user_id, reservation_id, amount, datetime.now().strftime("%Y-%m-%d %H:%M")),
            )
            return cur.lastrowid

    def get_transactions(self):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT t.id, a.username, h.name, t.reservation_id, t.amount, t.date
                FROM transactions t
                JOIN accounts a ON t.user_id = a.id
                JOIN reservations r ON t.reservation_id = r.id
                JOIN halls h ON r.hall_id = h.id
                ORDER BY t.id DESC
                """
            ).fetchall()
        return [tuple(r) for r in rows]

    # -- stats ------------------------------------------------------------
    def get_stats(self, user_id=None):
        today = datetime.now().strftime("%Y-%m-%d")
        with self._connect() as conn:
            stats = {
                "halls": conn.execute("SELECT COUNT(*) FROM halls").fetchone()[0],
                "reservations": conn.execute(
                    "SELECT COUNT(*) FROM reservations WHERE status = 'Confirmed'"
                ).fetchone()[0],
                "revenue": conn.execute(
                    "SELECT COALESCE(SUM(amount), 0) FROM transactions"
                ).fetchone()[0],
                "users": conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0],
            }
            if user_id is not None:
                stats["my_upcoming"] = conn.execute(
                    "SELECT COUNT(*) FROM reservations WHERE user_id = ?"
                    " AND status = 'Confirmed' AND date >= ?",
                    (user_id, today),
                ).fetchone()[0]
                stats["my_spent"] = conn.execute(
                    "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE user_id = ?",
                    (user_id,),
                ).fetchone()[0]
                nxt = conn.execute(
                    "SELECT h.name, r.date, r.start_time FROM reservations r"
                    " JOIN halls h ON r.hall_id = h.id"
                    " WHERE r.user_id = ? AND r.status = 'Confirmed' AND r.date >= ?"
                    " ORDER BY r.date, r.start_time LIMIT 1",
                    (user_id, today),
                ).fetchone()
                stats["next_booking"] = tuple(nxt) if nxt else None
        return stats


# Backwards-compatible alias for the original (misspelled) module name.
db_manegar = DatabaseManager
