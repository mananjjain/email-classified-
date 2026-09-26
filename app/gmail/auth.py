"""
Gmail OAuth 2.0 Authentication module.
Handles token loading, token refresh, and interactive OAuth flow.
"""

import os
from pathlib import Path
from typing import Optional, Any
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build, Resource

from app.config import CREDENTIALS_FILE, TOKEN_FILE, GMAIL_SCOPES, has_credentials_file, has_token_file


class GmailAuthError(Exception):
    """Custom exception raised when Gmail authentication fails."""
    pass


def get_stored_credentials() -> Optional[Credentials]:
    """
    Loads saved credentials from token.json if available and valid/refreshable.
    Returns None if token is invalid or missing.
    """
    if not has_token_file():
        return None

    try:
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, GMAIL_SCOPES)
        if creds and creds.valid:
            return creds
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                with open(TOKEN_FILE, "w", encoding="utf-8") as token_out:
                    token_out.write(creds.to_json())
                return creds
            except Exception:
                return None
        return None
    except Exception:
        return None


def authenticate_gmail(allow_interactive: bool = True) -> Credentials:
    """
    Authenticates with Google OAuth 2.0.
    1. Reuses token.json if valid or refreshable.
    2. Opens interactive OAuth flow if allowed and credentials.json is present.
    3. Saves new token to token.json.
    """
    creds = get_stored_credentials()
    if creds:
        return creds

    if not has_credentials_file():
        raise GmailAuthError(
            f"Missing '{CREDENTIALS_FILE}'. Please download your OAuth client credentials "
            "JSON file from Google Cloud Console and place it in the project root."
        )

    if not allow_interactive:
        raise GmailAuthError("Interactive login is required, but allow_interactive is False.")

    try:
        import json
        import urllib.parse

        # Check if the credentials file is for a 'web' or 'installed' client
        flow_port = 0
        with open(CREDENTIALS_FILE, "r", encoding="utf-8") as f:
            raw_creds = json.load(f)

        if "web" in raw_creds:
            redirect_uris = raw_creds["web"].get("redirect_uris", [])
            # If redirect URIs with localhost ports are configured, extract port
            for uri in redirect_uris:
                parsed = urllib.parse.urlparse(uri)
                if parsed.hostname in ("localhost", "127.0.0.1") and parsed.port:
                    flow_port = parsed.port
                    break
            if flow_port == 0 and redirect_uris:
                # Default to port 8080 for web clients if specified
                flow_port = 8080

        flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, GMAIL_SCOPES)
        creds = flow.run_local_server(
            port=flow_port,
            prompt="consent",
            access_type="offline"
        )
        
        # Save the token for future runs
        with open(TOKEN_FILE, "w", encoding="utf-8") as token_out:
            token_out.write(creds.to_json())

        return creds
    except Exception as exc:
        raise GmailAuthError(f"OAuth authentication failed: {exc}") from exc


def get_gmail_service(allow_interactive: bool = False) -> Resource:
    """
    Returns an authorized Gmail API service Resource instance (userId='me').
    """
    creds = authenticate_gmail(allow_interactive=allow_interactive)
    return build("gmail", "v1", credentials=creds)


def check_auth_status() -> dict[str, Any]:
    """
    Inspects current Gmail authentication state without triggering an interactive browser popup.
    """
    has_creds = has_credentials_file()
    has_tok = has_token_file()
    
    if not has_creds and not has_tok:
        return {
            "authenticated": False,
            "has_credentials": False,
            "has_token": False,
            "user_email": None,
            "error": "credentials.json is missing. Please add OAuth client credentials."
        }

    try:
        creds = get_stored_credentials()
        if creds and creds.valid:
            # Query user profile for email address
            service = build("gmail", "v1", credentials=creds)
            profile = service.users().getProfile(userId="me").execute()
            return {
                "authenticated": True,
                "has_credentials": has_creds,
                "has_token": True,
                "user_email": profile.get("emailAddress", "me"),
                "error": None
            }
        elif has_creds:
            return {
                "authenticated": False,
                "has_credentials": True,
                "has_token": has_tok,
                "user_email": None,
                "error": "Authentication required. Please click 'Connect Gmail' to log in."
            }
        else:
            return {
                "authenticated": False,
                "has_credentials": False,
                "has_token": has_tok,
                "user_email": None,
                "error": "Token expired and credentials.json is missing to re-authenticate."
            }
    except Exception as exc:
        return {
            "authenticated": False,
            "has_credentials": has_creds,
            "has_token": has_tok,
            "user_email": None,
            "error": str(exc)
        }
