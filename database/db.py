import sqlite3
from pathlib import Path
from config import Config

def connect():
    Path(Config.DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
    con=sqlite3.connect(Config.DATABASE_PATH)
    con.row_factory=sqlite3.Row
    con.execute('PRAGMA foreign_keys = ON')
    return con

def init_db():
    with connect() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS documents (
          id TEXT PRIMARY KEY, filename TEXT NOT NULL, stored_name TEXT NOT NULL,
          file_type TEXT NOT NULL, file_size INTEGER NOT NULL, status TEXT NOT NULL,
          chunk_count INTEGER DEFAULT 0, created_at TEXT NOT NULL, error TEXT
        );
        CREATE TABLE IF NOT EXISTS conversations (
          id TEXT PRIMARY KEY, title TEXT NOT NULL, mode TEXT NOT NULL DEFAULT 'document',
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
          id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
          role TEXT NOT NULL, content TEXT NOT NULL, sources TEXT,
          created_at TEXT NOT NULL,
          FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS activity (
          id INTEGER PRIMARY KEY AUTOINCREMENT, event TEXT NOT NULL,
          detail TEXT, created_at TEXT NOT NULL
        );
        ''')
