"""
SQLite Database module for email storage and duplicate prevention.
"""

import sqlite3
import contextlib
from typing import Optional, Any, Generator
from pathlib import Path
from app.config import DATABASE_PATH
from app.ai.schemas import EmailClassification


class Database:
    """
    Thread-safe SQLite database manager for the AI Email Classification System.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DATABASE_PATH
        # Ensure parent directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    @contextlib.contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager yielding a SQLite connection with Row factory that closes cleanly."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_db(self) -> None:
        """Creates the emails table and indexes if they do not exist."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS emails (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    gmail_message_id TEXT UNIQUE NOT NULL,
                    thread_id TEXT,
                    sender TEXT,
                    subject TEXT,
                    date TEXT,
                    body TEXT,
                    category TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    reason TEXT,
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_emails_gmail_id ON emails(gmail_message_id);
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_emails_category ON emails(category);
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_emails_priority ON emails(priority);
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_emails_processed_at ON emails(processed_at);
            """)
            conn.commit()

    def is_email_processed(self, gmail_message_id: str) -> bool:
        """Checks if a Gmail message ID has already been classified and stored."""
        if not gmail_message_id:
            return False
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM emails WHERE gmail_message_id = ? LIMIT 1;",
                (gmail_message_id,)
            )
            return cursor.fetchone() is not None

    def get_unprocessed_ids(self, candidate_ids: list[str]) -> set[str]:
        """
        Given a list of message IDs, returns the subset of IDs that do NOT exist in the database.
        """
        if not candidate_ids:
            return set()
        
        placeholders = ",".join("?" for _ in candidate_ids)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"SELECT gmail_message_id FROM emails WHERE gmail_message_id IN ({placeholders});",
                candidate_ids
            )
            existing_ids = {row["gmail_message_id"] for row in cursor.fetchall()}
            return set(candidate_ids) - existing_ids

    def save_email(
        self,
        email_data: dict[str, Any],
        classification: EmailClassification
    ) -> int:
        """
        Inserts a newly classified email into the database.
        Uses INSERT OR IGNORE / REPLACE to prevent duplicate constraints.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO emails (
                    gmail_message_id,
                    thread_id,
                    sender,
                    subject,
                    date,
                    body,
                    category,
                    priority,
                    reason,
                    processed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                email_data.get("id"),
                email_data.get("thread_id", ""),
                email_data.get("sender", "Unknown"),
                email_data.get("subject", "(No Subject)"),
                email_data.get("date", "Unknown Date"),
                email_data.get("body", ""),
                classification.category,
                classification.priority,
                classification.reason,
            ))
            conn.commit()
            return cursor.lastrowid or 0

    def get_all_emails(
        self,
        category_filter: Optional[str] = None,
        priority_filter: Optional[str] = None,
        search_query: Optional[str] = None,
        limit: int = 200,
        offset: int = 0
    ) -> list[dict[str, Any]]:
        """
        Retrieves emails with optional category, priority, and text search filters.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM emails WHERE 1=1"
            params: list[Any] = []

            if category_filter and category_filter != "ALL":
                query += " AND category = ?"
                params.append(category_filter)

            if priority_filter and priority_filter != "ALL":
                query += " AND priority = ?"
                params.append(priority_filter)

            if search_query and search_query.strip():
                query += " AND (subject LIKE ? OR sender LIKE ? OR body LIKE ? OR reason LIKE ?)"
                wildcard = f"%{search_query.strip()}%"
                params.extend([wildcard, wildcard, wildcard, wildcard])

            query += " ORDER BY processed_at DESC, id DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_stats(self) -> dict[str, int]:
        """
        Computes aggregate statistics for the dashboard.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) AS total FROM emails;")
            total = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) AS important FROM emails WHERE category = 'IMPORTANT';")
            important = cursor.fetchone()["important"]

            cursor.execute("SELECT COUNT(*) AS not_important FROM emails WHERE category = 'NOT_IMPORTANT';")
            not_important = cursor.fetchone()["not_important"]

            cursor.execute("SELECT COUNT(*) AS high_priority FROM emails WHERE priority = 'HIGH';")
            high_priority = cursor.fetchone()["high_priority"]

            cursor.execute("SELECT COUNT(*) AS low_priority FROM emails WHERE priority = 'LOW';")
            low_priority = cursor.fetchone()["low_priority"]

            return {
                "total": total,
                "important": important,
                "not_important": not_important,
                "high_priority": high_priority,
                "low_priority": low_priority,
            }

    def delete_email(self, email_id: int) -> bool:
        """Deletes an email record by database ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM emails WHERE id = ?;", (email_id,))
            conn.commit()
            return cursor.rowcount > 0

    def clear_all_emails(self) -> int:
        """Deletes all records from the emails table."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM emails;")
            count = cursor.rowcount
            conn.commit()
            return count

    def get_email_by_id(self, email_id: int) -> Optional[dict[str, Any]]:
        """Retrieves a single email record by database ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM emails WHERE id = ?;", (email_id,))
            row = cursor.fetchone()
            return dict(row) if row else None


# Module-level helper instances
_default_db: Optional[Database] = None


def get_db(db_path: Optional[str] = None) -> Database:
    """Returns the default Database singleton or a new instance for a custom path."""
    global _default_db
    if db_path is not None:
        return Database(db_path)
    if _default_db is None:
        _default_db = Database()
    return _default_db


def init_db(db_path: Optional[str] = None) -> None:
    get_db(db_path).init_db()


def is_email_processed(gmail_message_id: str, db_path: Optional[str] = None) -> bool:
    return get_db(db_path).is_email_processed(gmail_message_id)


def get_unprocessed_ids(candidate_ids: list[str], db_path: Optional[str] = None) -> set[str]:
    return get_db(db_path).get_unprocessed_ids(candidate_ids)


def save_email(email_data: dict[str, Any], classification: EmailClassification, db_path: Optional[str] = None) -> int:
    return get_db(db_path).save_email(email_data, classification)


def get_all_emails(
    category_filter: Optional[str] = None,
    priority_filter: Optional[str] = None,
    search_query: Optional[str] = None,
    limit: int = 200,
    offset: int = 0,
    db_path: Optional[str] = None
) -> list[dict[str, Any]]:
    return get_db(db_path).get_all_emails(
        category_filter=category_filter,
        priority_filter=priority_filter,
        search_query=search_query,
        limit=limit,
        offset=offset
    )


def get_stats(db_path: Optional[str] = None) -> dict[str, int]:
    return get_db(db_path).get_stats()


def delete_email(email_id: int, db_path: Optional[str] = None) -> bool:
    return get_db(db_path).delete_email(email_id)


def clear_all_emails(db_path: Optional[str] = None) -> int:
    return get_db(db_path).clear_all_emails()


def get_email_by_id(email_id: int, db_path: Optional[str] = None) -> Optional[dict[str, Any]]:
    return get_db(db_path).get_email_by_id(email_id)
