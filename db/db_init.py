"""
db_init.py – Initialize the SQLite database from schema.sql
Works in both flat-project layout (all files in root) and
subdirectory layout (db/ folder).
"""
import sqlite3
import os

_HERE = os.path.dirname(os.path.abspath(__file__))

# Database lives in data/ folder next to this file (or parent if in db/)
_DATA_DIR = os.path.join(_HERE, "data")
if not os.path.isdir(_DATA_DIR):
    # Try parent directory's data/
    _DATA_DIR = os.path.join(os.path.dirname(_HERE), "data")

os.makedirs(_DATA_DIR, exist_ok=True)

DB_PATH = os.path.join(_DATA_DIR, "alumni_observatory.db")

# Schema can be next to this file OR in the project root
_schema_candidates = [
    os.path.join(_HERE, "schema.sql"),
    os.path.join(os.path.dirname(_HERE), "schema.sql"),
]
SCHEMA_PATH = next((p for p in _schema_candidates if os.path.exists(p)), _schema_candidates[0])


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.commit()
    return conn


def init_db():
    if not os.path.exists(SCHEMA_PATH):
        raise FileNotFoundError(
            f"schema.sql not found. Looked at: {SCHEMA_PATH}\n"
            f"Make sure schema.sql is in the project root or next to db_init.py."
        )
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        sql = f.read()
    conn = get_connection()
    conn.executescript(sql)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"[DB] Initialized → {DB_PATH}")
