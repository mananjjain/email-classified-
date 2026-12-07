"""
AI Email Classification System
Entry point for launching the Streamlit Web Application.
"""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ui.common_dashboard import run_common_dashboard
from app.database import init_db

if __name__ == "__main__":
    # Ensure database tables exist
    init_db()
    # Run the unified common dashboard (LinkedIn, X, Email)
    run_common_dashboard()
