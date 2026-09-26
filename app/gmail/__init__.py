"""
Gmail API integration module.
Provides OAuth 2.0 authentication and email retrieval functions.
"""

from .auth import get_gmail_service, authenticate_gmail, check_auth_status
from .reader import get_recent_emails, fetch_and_clean_email

__all__ = [
    "get_gmail_service",
    "authenticate_gmail",
    "check_auth_status",
    "get_recent_emails",
    "fetch_and_clean_email",
]
