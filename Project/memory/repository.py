from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Optional


class SQLiteRepository:
    """Repository for CRUD operations over a SQLite database."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path or "memory/app.db").resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_schema(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS websites (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS selectors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    website_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    value TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (website_id) REFERENCES websites(id)
                );

                CREATE TABLE IF NOT EXISTS failures (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    website_id INTEGER NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (website_id) REFERENCES websites(id)
                );

                CREATE TABLE IF NOT EXISTS repairs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    website_id INTEGER NOT NULL,
                    summary TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (website_id) REFERENCES websites(id)
                );

                CREATE TABLE IF NOT EXISTS successful_scripts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    website_id INTEGER NOT NULL,
                    script_text TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (website_id) REFERENCES websites(id)
                );
                """
            )

    def create_website(self, url: str) -> int:
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO websites (url) VALUES (?) ON CONFLICT(url) DO NOTHING",
                (url,),
            )
            connection.commit()
            if cursor.lastrowid:
                return int(cursor.lastrowid)
            row = connection.execute("SELECT id FROM websites WHERE url = ?", (url,)).fetchone()
            return int(row["id"])

    def get_website(self, url: str) -> Optional[dict[str, Any]]:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM websites WHERE url = ?", (url,)).fetchone()
            return dict(row) if row else None

    def list_websites(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM websites ORDER BY created_at DESC").fetchall()
            return [dict(row) for row in rows]

    def create_selector(self, website_url: str, name: str, value: str) -> int:
        website_id = self.create_website(website_url)
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO selectors (website_id, name, value) VALUES (?, ?, ?)",
                (website_id, name, value),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def list_selectors(self, website_url: str) -> list[dict[str, Any]]:
        website_id = self._get_website_id(website_url)
        if website_id is None:
            return []
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM selectors WHERE website_id = ? ORDER BY created_at DESC",
                (website_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def create_failure(self, website_url: str, message: str) -> int:
        website_id = self.create_website(website_url)
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO failures (website_id, message) VALUES (?, ?)",
                (website_id, message),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def list_failures(self, website_url: str) -> list[dict[str, Any]]:
        website_id = self._get_website_id(website_url)
        if website_id is None:
            return []
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM failures WHERE website_id = ? ORDER BY created_at DESC",
                (website_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def create_repair(self, website_url: str, summary: str) -> int:
        website_id = self.create_website(website_url)
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO repairs (website_id, summary) VALUES (?, ?)",
                (website_id, summary),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def list_repairs(self, website_url: str) -> list[dict[str, Any]]:
        website_id = self._get_website_id(website_url)
        if website_id is None:
            return []
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM repairs WHERE website_id = ? ORDER BY created_at DESC",
                (website_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def create_successful_script(self, website_url: str, script_text: str) -> int:
        website_id = self.create_website(website_url)
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO successful_scripts (website_id, script_text) VALUES (?, ?)",
                (website_id, script_text),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def list_successful_scripts(self, website_url: str) -> list[dict[str, Any]]:
        website_id = self._get_website_id(website_url)
        if website_id is None:
            return []
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM successful_scripts WHERE website_id = ? ORDER BY created_at DESC",
                (website_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def _get_website_id(self, website_url: str) -> Optional[int]:
        with self._connect() as connection:
            row = connection.execute("SELECT id FROM websites WHERE url = ?", (website_url,)).fetchone()
            return int(row["id"]) if row else None
