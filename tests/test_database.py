"""
Unit tests for the SQLite database layer and duplicate prevention.
"""

import os
import tempfile
from app.database.db import Database
from app.ai.schemas import EmailClassification


def test_database_init_and_crud():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_emails.db")
        db = Database(db_path=db_path)
        
        # Test empty stats
        stats = db.get_stats()
        assert stats["total"] == 0
        assert stats["important"] == 0
        assert stats["not_important"] == 0

        # Test insert email
        sample_email = {
            "id": "msg_001",
            "thread_id": "thread_001",
            "sender": "hr@google.com",
            "subject": "Interview Invitation: Senior Developer",
            "date": "2026-09-27",
            "body": "Congratulations, we would like to schedule an interview."
        }
        classification = EmailClassification(
            category="IMPORTANT",
            priority="HIGH",
            reason="Interview invitation requiring candidate response."
        )

        row_id = db.save_email(sample_email, classification)
        assert row_id > 0

        # Verify duplicate check
        assert db.is_email_processed("msg_001") is True
        assert db.is_email_processed("msg_999") is False

        # Verify get_unprocessed_ids
        unprocessed = db.get_unprocessed_ids(["msg_001", "msg_002", "msg_003"])
        assert unprocessed == {"msg_002", "msg_003"}

        # Verify stats updated
        stats = db.get_stats()
        assert stats["total"] == 1
        assert stats["important"] == 1
        assert stats["high_priority"] == 1

        # Verify query filters
        records = db.get_all_emails(category_filter="IMPORTANT")
        assert len(records) == 1
        assert records[0]["gmail_message_id"] == "msg_001"

        records_not = db.get_all_emails(category_filter="NOT_IMPORTANT")
        assert len(records_not) == 0

        # Verify delete
        deleted = db.delete_email(records[0]["id"])
        assert deleted is True
        assert db.get_stats()["total"] == 0
