"""
Configuration module for AI Email Classification System.
Loads environment variables and provides centralized application settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory (project root)
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

# Ollama Settings
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# SQLite Database Settings
DATABASE_PATH: str = os.getenv("DATABASE_PATH", str(BASE_DIR / "emails.db"))
if not os.path.isabs(DATABASE_PATH):
    DATABASE_PATH = str(BASE_DIR / DATABASE_PATH)

# Sync Settings
MAX_EMAILS_PER_SYNC: int = int(os.getenv("MAX_EMAILS_PER_SYNC", "50"))

# Gmail OAuth Settings
CREDENTIALS_FILE: str = os.getenv("CREDENTIALS_FILE", str(BASE_DIR / "credentials.json"))
if not os.path.isabs(CREDENTIALS_FILE):
    CREDENTIALS_FILE = str(BASE_DIR / CREDENTIALS_FILE)

TOKEN_FILE: str = os.getenv("TOKEN_FILE", str(BASE_DIR / "token.json"))
if not os.path.isabs(TOKEN_FILE):
    TOKEN_FILE = str(BASE_DIR / TOKEN_FILE)

# Gmail Scopes: minimal required scope for reading emails
GMAIL_SCOPES: list[str] = [
    "https://www.googleapis.com/auth/gmail.readonly"
]


def has_credentials_file() -> bool:
    """Check if Google OAuth client credentials.json exists."""
    return Path(CREDENTIALS_FILE).exists()


def has_token_file() -> bool:
    """Check if Google OAuth token.json exists."""
    return Path(TOKEN_FILE).exists()
