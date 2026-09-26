# 📬 AI Email Classification System

An intelligent, privacy-focused email categorization platform powered by **LangChain**, **Ollama**, **Qwen3**, **Gmail API**, **SQLite**, and **Streamlit**.

The application automatically connects to your primary Gmail account, fetches newly received messages, and classifies them into **IMPORTANT** or **NOT_IMPORTANT** with structured reasoning and priority assessment (`HIGH` / `LOW`), completely locally on your machine without leaking email content to external cloud LLMs.

---

## 📑 Table of Contents

- [1. Project Architecture](#1-project-architecture)
- [2. Technology Stack](#2-technology-stack)
- [3. Key Features](#3-key-features)
- [4. Prerequisites](#4-prerequisites)
- [5. Google Cloud & Gmail API Setup](#5-google-cloud--gmail-api-setup)
- [6. Ollama & Qwen Model Setup](#6-ollama--qwen-model-setup)
- [7. Installation & Configuration](#7-installation--configuration)
- [8. Running the Application](#8-running-the-application)
- [9. Project Structure](#9-project-structure)
- [10. How Classification Works](#10-how-classification-works)
- [11. Database Schema & Duplicate Prevention](#11-database-schema--duplicate-prevention)
- [12. Troubleshooting](#12-troubleshooting)

---

## 1. Project Architecture

```
                                    +--------------------+
                                    |    User Browser    |
                                    |  (Streamlit UI)    |
                                    +---------+----------+
                                              |
                                    [ 🔄 Sync Gmail ]
                                              |
                                              v
                                  +-----------------------+
                                  |    Gmail API (OAuth)  |
                                  |  Fetch Recent Emails  |
                                  +-----------+-----------+
                                              |
                                              v
                              +-------------------------------+
                              |    SQLite Duplicate Filter    |
                              |  (Check gmail_message_id)     |
                              +---------------+---------------+
                                              |
                                      [ Unprocessed IDs ]
                                              |
                                              v
                                  +-----------------------+
                                  |  HTML / Text Cleaner  |
                                  |   (BeautifulSoup4)    |
                                  +-----------+-----------+
                                              |
                                              v
                            +-----------------------------------+
                            |  LangChain ChatPromptTemplate     |
                            |  + Strict Classification Rules    |
                            +-----------------+-----------------+
                                              |
                                              v
                            +-----------------------------------+
                            |      LangChain ChatOllama         |
                            |       (Local Qwen3 Model)         |
                            +-----------------+-----------------+
                                              |
                                              v
                            +-----------------------------------+
                            |     Pydantic Structured Output    |
                            |  category, priority, reason       |
                            +-----------------+-----------------+
                                              |
                                              v
                              +-------------------------------+
                              |      SQLite Database Save     |
                              |        (emails table)         |
                              +---------------+---------------+
                                              |
                                              v
                                    +--------------------+
                                    |    Streamlit UI    |
                                    | Metrics & Card Feed|
                                    +--------------------+
```

---

## 2. Technology Stack

- **Python 3.10+**: Core programming language.
- **Gmail API & Google OAuth 2.0**: Secure authentication (`token.json` / `credentials.json`) and message retrieval (`userId="me"`).
- **LangChain (`langchain-core`, `langchain-ollama`)**: Central AI orchestration framework utilizing prompt templates, model bindings, and structured Pydantic output.
- **Ollama & Qwen3**: Fast, local open-source LLM inference runtime.
- **SQLite**: Local relational database with duplicate detection indexes.
- **Streamlit**: Responsive web UI dashboard with statistics, filter bars, and card feeds.
- **BeautifulSoup4**: HTML sanitization and text normalization.

---

## 3. Key Features

- 🔒 **100% Local & Privacy-Preserving**: Email content is analyzed on your local machine using Ollama and Qwen3; no email text is sent to third-party cloud LLM APIs.
- 🚫 **Strict Duplicate Prevention**: Emails are indexed by `gmail_message_id`. Re-syncing skips existing emails automatically.
- 🤖 **Structured AI Classification**:
  - `category`: `IMPORTANT` or `NOT_IMPORTANT`
  - `priority`: `HIGH` or `LOW`
  - `reason`: Short, concise explanation for triage rationale
- 📊 **Interactive Metrics**: Track total processed, important, not important, and high priority email counts.
- 🔍 **Dynamic Filtering & Search**: Filter by category, priority, or search across subject, sender, body, and AI reason.
- 🧪 **AI Playground**: Built-in test sandbox to try custom email bodies and inspect LangChain output in real-time.

---

## 4. Prerequisites

1. **Python 3.10+** installed on your system.
2. **Ollama** installed and running locally ([ollama.com](https://ollama.com)).
3. A **Google Cloud account** to generate OAuth 2.0 client credentials.

---

## 5. Google Cloud & Gmail API Setup

To connect to your Gmail account using OAuth 2.0:

1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (e.g. `Email-Classifier`).
3. Navigate to **APIs & Services > Library**.
4. Search for **Gmail API** and click **Enable**.
5. Navigate to **APIs & Services > OAuth consent screen**:
   - User Type: **External**
   - Fill in App Name (e.g., `Email Classifier`) and your email address.
   - Under **Scopes**, add `https://www.googleapis.com/auth/gmail.readonly`.
   - Under **Test users**, add your own Gmail address.
6. Navigate to **APIs & Services > Credentials**:
   - Click **+ Create Credentials > OAuth client ID**.
   - Application type: **Desktop app**.
   - Name: `Email Classifier Desktop`.
   - Click **Create**.
7. Download the client secret JSON file, rename it to `credentials.json`, and place it in the root directory of this project:
   ```text
   c:/Users/manan/Desktop/email/credentials.json
   ```

---

## 6. Ollama & Qwen Model Setup

1. Start the Ollama background service:
   ```bash
   ollama serve
   ```
2. Pull the default **Qwen3** model:
   ```bash
   ollama pull qwen3
   ```
   *(Alternatively, for systems with lower RAM, pull `qwen2.5:1.5b` or `qwen2.5:3b`)*:
   ```bash
   ollama pull qwen2.5:1.5b
   ```

---

## 7. Installation & Configuration

1. **Clone or navigate to the repository:**
   ```bash
   cd c:/Users/manan/Desktop/email
   ```

2. **Create and activate a virtual environment (optional but recommended):**
   ```bash
   python -m venv venv
   # On Windows (PowerShell):
   venv\Scripts\Activate.ps1
   # On Linux/macOS:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
   Adjust settings in `.env` if desired:
   ```ini
   OLLAMA_MODEL=qwen3
   OLLAMA_BASE_URL=http://localhost:11434
   DATABASE_PATH=emails.db
   MAX_EMAILS_PER_SYNC=50
   CREDENTIALS_FILE=credentials.json
   TOKEN_FILE=token.json
   ```

---

## 8. Running the Application

Launch the Streamlit web dashboard:

```bash
streamlit run main.py
```

Open your browser at `http://localhost:8501`.

1. In the sidebar, click **"🔐 Connect Gmail Account"** to perform the one-time Google OAuth authorization.
2. Click **"🔄 Sync Gmail"** to fetch and classify your latest emails.
3. Review your categorized emails, AI reasoning, and priority badges!

---

## 9. Project Structure

```text
email/
│
├── app/
│   ├── __init__.py
│   ├── config.py                 # Centralized configuration & environment loader
│   │
│   ├── gmail/                    # Gmail integration package
│   │   ├── __init__.py
│   │   ├── auth.py               # Google OAuth 2.0 authentication flow
│   │   └── reader.py             # Message fetching, MIME parser & HTML cleaner
│   │
│   ├── ai/                       # LangChain & Ollama orchestration
│   │   ├── __init__.py
│   │   ├── schemas.py            # Pydantic structured output model
│   │   ├── prompt.py             # ChatPromptTemplate with strict classification rules
│   │   └── classifier.py         # LangChain ChatOllama classification pipeline
│   │
│   ├── database/                 # SQLite storage layer
│   │   ├── __init__.py
│   │   └── db.py                 # Schema definition, queries, and duplicate check
│   │
│   └── ui/                       # Web Dashboard
│       ├── __init__.py
│       └── dashboard.py          # Streamlit UI, stats, cards, filters & tester
│
├── tests/                        # Automated unit tests
│   ├── test_database.py
│   └── test_parser.py
│
├── main.py                       # Application entry point
├── requirements.txt              # Project dependencies
├── .env.example                  # Environment configuration template
├── .env                          # Local environment settings
├── .gitignore                    # Sensitive files ignore list
└── README.md                     # Documentation
```

---

## 10. How Classification Works

### Classification Rules

1. **IMPORTANT**:
   - Job opportunities & interview invitations
   - Internships, placement, academic & college communication
   - Assignment / project deadlines & examination schedules
   - Banking / financial alerts, payment failures, transaction receipts
   - Security alerts, password resets, suspicious logins
   - Meeting invites, calendar appointments, official government notices
   - Any message requiring direct user action

2. **NOT_IMPORTANT**:
   - Marketing campaigns, shopping discounts & coupons
   - Generic company newsletters & blog digests
   - Social media notifications (friend requests, recommendations)
   - Entertainment & streaming recommendations
   - Automated low-value notifications

### Structured Output Format

LangChain enforces structured output matching this schema:

```json
{
  "category": "IMPORTANT",
  "priority": "HIGH",
  "reason": "The email contains an interview invitation for an AI Engineer role requiring candidate confirmation."
}
```

---

## 11. Database Schema & Duplicate Prevention

Emails are stored in `emails.db`:

```sql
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

CREATE INDEX IF NOT EXISTS idx_emails_gmail_id ON emails(gmail_message_id);
CREATE INDEX IF NOT EXISTS idx_emails_category ON emails(category);
CREATE INDEX IF NOT EXISTS idx_emails_priority ON emails(priority);
CREATE INDEX IF NOT EXISTS idx_emails_processed_at ON emails(processed_at);
```

### Duplicate Prevention Flow

```text
Incoming Gmail Message ID
          │
          ▼
Does ID exist in SQLite?
   ├── YES ──> Skip immediately (0 LLM compute spent)
   └── NO  ──> Clean body ──> LangChain ──> Save to DB
```

---

## 12. Troubleshooting

### 1. `credentials.json` missing
- Download your OAuth 2.0 Client credentials JSON from Google Cloud Console and save it as `credentials.json` in the project root.

### 2. Ollama connection error / Offline
- Ensure Ollama is running in the background:
  ```bash
  ollama serve
  ```
- Check model availability:
  ```bash
  ollama list
  ```

### 3. Model requires more system memory (RAM limit)
- If your system memory is tight when loading the 8B model, switch to a lightweight model:
  ```bash
  ollama pull qwen2.5:1.5b
  ```
- Select `qwen2.5:1.5b` in the Streamlit sidebar or set `OLLAMA_MODEL=qwen2.5:1.5b` in your `.env`.

### 4. Expired OAuth Token
- Click **"Re-authenticate Account"** in the sidebar to refresh or generate a new `token.json`.
