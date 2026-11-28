"""SQLite helpers. One connection per request (stored on flask.g)."""
import sqlite3
from pathlib import Path
from flask import current_app, g

SCHEMA = Path(__file__).resolve().parent / "schema.sql"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row          # rows behave like dicts
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    """Create tables if they don't exist and register teardown."""
    app.teardown_appcontext(close_db)
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.executescript(SCHEMA.read_text())
    conn.commit()
    conn.close()
