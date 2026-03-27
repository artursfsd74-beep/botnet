import sqlite3
import os
from datetime import datetime, timedelta

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.db")


def _connect():
    return sqlite3.connect(DB)


def init():
    con = _connect()
    con.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id      INTEGER PRIMARY KEY,
            sub     INTEGER DEFAULT 0,
            expires TEXT
        )
    """)
    con.commit()
    con.close()


def ensure_user(uid: int):
    con = _connect()
    con.execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (uid,))
    con.commit()
    con.close()


def give_sub(uid: int, days: int):
    exp = (datetime.now() + timedelta(days=days)).isoformat()
    con = _connect()
    con.execute("INSERT INTO users (id, sub, expires) VALUES (?, 1, ?) ON CONFLICT(id) DO UPDATE SET sub=1, expires=excluded.expires", (uid, exp))
    con.commit()
    con.close()


def remove_sub(uid: int):
    con = _connect()
    con.execute("UPDATE users SET sub=0, expires=NULL WHERE id=?", (uid,))
    con.commit()
    con.close()


def has_sub(uid: int) -> bool:
    con = _connect()
    row = con.execute("SELECT sub, expires FROM users WHERE id=?", (uid,)).fetchone()
    con.close()
    if not row or not row[0]:
        return False
    if row[1] and datetime.fromisoformat(row[1]) <= datetime.now():
        remove_sub(uid)
        return False
    return True


def sub_expires(uid: int) -> str | None:
    con = _connect()
    row = con.execute("SELECT expires FROM users WHERE id=?", (uid,)).fetchone()
    con.close()
    if row and row[0]:
        return datetime.fromisoformat(row[0]).strftime("%d.%m.%Y %H:%M")
    return None
