"""
Database package for local SQLite persistence.
"""

from .db import (
    init_db,
    is_email_processed,
    get_unprocessed_ids,
    save_email,
    get_all_emails,
    get_stats,
    delete_email,
    clear_all_emails,
    get_email_by_id,
    Database,
)

__all__ = [
    "init_db",
    "is_email_processed",
    "get_unprocessed_ids",
    "save_email",
    "get_all_emails",
    "get_stats",
    "delete_email",
    "clear_all_emails",
    "get_email_by_id",
    "Database",
]
