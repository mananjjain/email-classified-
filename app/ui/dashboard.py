"""
Streamlit Web Dashboard for AI Email Classification System.
Provides a modern visual interface for email sync, classification inspection, and metrics.
"""

import sys
from pathlib import Path

# Add project root directory to sys.path so 'import app' always resolves regardless of working directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import time
import html
import streamlit as st

from app.config import (
    OLLAMA_MODEL,
    OLLAMA_BASE_URL,
    DATABASE_PATH,
    MAX_EMAILS_PER_SYNC,
    CREDENTIALS_FILE,
    TOKEN_FILE,
    has_credentials_file,
    has_token_file,
)
from app.gmail.auth import check_auth_status, authenticate_gmail, get_gmail_service, GmailAuthError
from app.gmail.reader import get_recent_emails
from app.ai.classifier import EmailClassifier, ClassificationError
from app.ai.schemas import EmailClassification
from app.database import db


def set_page_styling():
    """Injects custom CSS for a polished, modern dashboard appearance."""
    st.markdown("""
        <style>
        /* Main Container & Font Styles */
        .main-header {
            font-size: 2.2rem;
            font-weight: 800;
            background: linear-gradient(135deg, #1E3A8A 0%, #3B82F6 50%, #60A5FA 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.2rem;
        }
        .sub-header {
            color: #64748B;
            font-size: 1.05rem;
            margin-bottom: 1.5rem;
        }

        /* Metric Cards */
        .stat-card {
            background-color: #FFFFFF;
            border-radius: 12px;
            padding: 1.2rem;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
            border: 1px solid #E2E8F0;
            text-align: center;
        }
        .stat-val {
            font-size: 2rem;
            font-weight: 700;
            color: #0F172A;
        }
        .stat-lbl {
            font-size: 0.85rem;
            font-weight: 600;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        /* Email Card */
        .email-card {
            background-color: #FFFFFF;
            border-radius: 12px;
            padding: 1.4rem;
            margin-bottom: 1.2rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
            border: 1px solid #E2E8F0;
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }
        .email-card:hover {
            box-shadow: 0 8px 20px rgba(0, 0, 0, 0.08);
        }
        .email-card.important {
            border-left: 6px solid #EF4444;
        }
        .email-card.not-important {
            border-left: 6px solid #94A3B8;
        }

        /* Badges */
        .badge-important {
            background-color: #FEE2E2;
            color: #991B1B;
            font-weight: 700;
            padding: 0.25rem 0.65rem;
            border-radius: 9999px;
            font-size: 0.8rem;
            display: inline-flex;
            align-items: center;
            gap: 0.3rem;
            border: 1px solid #FECACA;
        }
        .badge-not-important {
            background-color: #F1F5F9;
            color: #475569;
            font-weight: 600;
            padding: 0.25rem 0.65rem;
            border-radius: 9999px;
            font-size: 0.8rem;
            display: inline-flex;
            align-items: center;
            gap: 0.3rem;
            border: 1px solid #E2E8F0;
        }
        .badge-priority-high {
            background-color: #FEF3C7;
            color: #92400E;
            font-weight: 700;
            padding: 0.2rem 0.55rem;
            border-radius: 6px;
            font-size: 0.75rem;
            border: 1px solid #FDE68A;
        }
        .badge-priority-low {
            background-color: #F3F4F6;
            color: #6B7280;
            font-weight: 600;
            padding: 0.2rem 0.55rem;
            border-radius: 6px;
            font-size: 0.75rem;
        }

        /* AI Reason Box */
        .reason-box {
            background-color: #F8FAFC;
            border-left: 3px solid #3B82F6;
            padding: 0.75rem 1rem;
            border-radius: 0 8px 8px 0;
            margin: 0.75rem 0;
            font-size: 0.92rem;
            color: #1E293B;
        }

        /* Subject & Meta */
        .email-subject {
            font-size: 1.15rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0.4rem 0 0.2rem 0;
        }
        .email-meta {
            font-size: 0.85rem;
            color: #64748B;
            margin-bottom: 0.5rem;
        }
        </style>
    """, unsafe_allow_html=True)


def render_sidebar():
    """Renders configuration, API connections, and Google Cloud guides in the sidebar."""
    with st.sidebar:
        st.markdown("### ⚙️ System Status & Config")
        
        # Check Ollama Status
        ollama_status = EmailClassifier.check_ollama_status(OLLAMA_BASE_URL)
        if ollama_status["available"]:
            st.success("🟢 **Ollama Server:** Online")
            installed_models = ollama_status.get("models", [])
            
            # Model Selector
            if "selected_model" not in st.session_state:
                if "qwen2.5:1.5b" in installed_models:
                    st.session_state["selected_model"] = "qwen2.5:1.5b"
                elif "qwen2.5:0.5b" in installed_models:
                    st.session_state["selected_model"] = "qwen2.5:0.5b"
                else:
                    st.session_state["selected_model"] = OLLAMA_MODEL
            current_model = st.session_state["selected_model"]

            if installed_models:
                # Put smallest models first for best low-RAM performance
                ordered_options = []
                for preferred in ["qwen2.5:0.5b", "qwen2.5:1.5b"]:
                    if preferred in installed_models:
                        ordered_options.append(preferred)
                for m in installed_models:
                    if m not in ordered_options:
                        ordered_options.append(m)

                selected_model = st.selectbox(
                    "🤖 LLM Model:",
                    options=ordered_options,
                    index=ordered_options.index(current_model) if current_model in ordered_options else 0,
                    help="Model used by LangChain for email classification. 'qwen2.5:0.5b' (397MB) uses least RAM and is fastest. 'qwen2.5:1.5b' is more accurate."
                )
                st.session_state["selected_model"] = selected_model
            else:
                st.session_state["selected_model"] = current_model
                st.info(f"Using default model: `{current_model}`")
        else:
            st.error("🔴 **Ollama Server:** Offline")
            st.caption(f"Error: {ollama_status.get('error')}")
            st.info("Start Ollama by running `ollama serve` in your terminal.")

        st.divider()

        # Gmail Authentication Status
        st.markdown("### 📬 Gmail Connection")
        auth_info = check_auth_status()
        
        if auth_info["authenticated"]:
            st.success(f" Connected: **{auth_info['user_email']}**")
            col_reauth, col_reset = st.columns(2)
            with col_reauth:
                if st.button("🔄 Re-auth", use_container_width=True):
                    try:
                        authenticate_gmail(allow_interactive=True)
                        st.success("Re-authenticated successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Auth error: {e}")
            with col_reset:
                if st.button("🗑️ Reset", use_container_width=True, help="Delete token.json and credentials.json"):
                    if Path(TOKEN_FILE).exists():
                        Path(TOKEN_FILE).unlink()
                    if Path(CREDENTIALS_FILE).exists():
                        Path(CREDENTIALS_FILE).unlink()
                    st.success("Credentials cleared!")
                    st.rerun()
        else:
            if auth_info["has_credentials"]:
                st.info("ℹ️ Ready to connect")
                if st.button("🔐 Connect Gmail Account", type="primary", use_container_width=True):
                    try:
                        with st.spinner("Opening Google OAuth Login in your browser..."):
                            authenticate_gmail(allow_interactive=True)
                        st.success("Successfully authenticated with Gmail!")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Authentication failed: {exc}")
            else:
                st.warning("⚠️ `credentials.json` required")

        # Always accessible Upload / Replace Credentials section
        with st.expander("📁 Upload / Replace credentials.json", expanded=(not auth_info["has_credentials"])):
            st.caption("Upload your OAuth Client JSON downloaded from Google Cloud Console:")
            uploaded_file = st.file_uploader(
                "Select credentials.json",
                type=["json"],
                key="credentials_uploader",
                help="Upload the client secret JSON file from Google Cloud Console."
            )
            if uploaded_file is not None:
                try:
                    import json
                    content = uploaded_file.read().decode("utf-8")
                    json.loads(content)  # Validate JSON structure
                    with open(CREDENTIALS_FILE, "w", encoding="utf-8") as f:
                        f.write(content)
                    # Clear old token if new credentials uploaded
                    if Path(TOKEN_FILE).exists():
                        Path(TOKEN_FILE).unlink()
                    st.success("✅ `credentials.json` saved successfully!")
                    time.sleep(1)
                    st.rerun()
                except Exception as err:
                    st.error(f"Invalid JSON file: {err}")

            st.markdown("---")
            raw_json_input = st.text_area(
                "Or paste JSON content directly:",
                height=90,
                placeholder='{"installed":{"client_id":"...","client_secret":"..."}}',
                key="raw_creds_input"
            )
            if st.button("💾 Save Pasted Credentials", use_container_width=True):
                if raw_json_input.strip():
                    try:
                        import json
                        json.loads(raw_json_input.strip())
                        with open(CREDENTIALS_FILE, "w", encoding="utf-8") as f:
                            f.write(raw_json_input.strip())
                        if Path(TOKEN_FILE).exists():
                            Path(TOKEN_FILE).unlink()
                        st.success("✅ `credentials.json` saved successfully!")
                        time.sleep(1)
                        st.rerun()
                    except Exception as err:
                        st.error(f"Invalid JSON: {err}")
                else:
                    st.warning("Please paste valid JSON content.")

            if auth_info["has_credentials"]:
                if st.button("🗑️ Delete Current credentials.json", type="secondary", use_container_width=True):
                    if Path(CREDENTIALS_FILE).exists():
                        Path(CREDENTIALS_FILE).unlink()
                    if Path(TOKEN_FILE).exists():
                        Path(TOKEN_FILE).unlink()
                    st.success("credentials.json removed!")
                    st.rerun()

        st.divider()

        # Sync Preferences & Query Filter
        st.markdown("### ⚙️ Sync Options")
        max_sync = st.slider(
            "Max Emails Per Sync:",
            min_value=5,
            max_value=100,
            value=MAX_EMAILS_PER_SYNC,
            step=5,
            help="Number of recent emails to retrieve from Gmail."
        )
        st.session_state["max_emails_per_sync"] = max_sync

        max_workers = st.slider(
            "⚡ Parallel Classification Workers:",
            min_value=1,
            max_value=5,
            value=1,
            help="Number of emails to classify concurrently. Set to 1 (sequential) to prevent memory errors on systems with limited RAM. Increase only if you have 8GB+ free RAM."
        )
        st.session_state["max_workers"] = max_workers

        st.divider()

        # Database Management
        st.markdown("### 🗄️ Database Management")
        st.caption(f"Path: `{DATABASE_PATH}`")
        if st.button("🗑️ Clear Stored Emails", type="secondary", use_container_width=True):
            count = db.clear_all_emails()
            st.success(f"Cleared {count} stored email records.")
            st.rerun()

        # Help / Instructions Expander
        with st.expander("❓ Setup Guide & Help"):
            st.markdown("""
            **1. Google OAuth Setup:**
            - Go to [Google Cloud Console](https://console.cloud.google.com/).
            - Create a Project & Enable **Gmail API**.
            - Create **OAuth Client ID** (Desktop Application).
            - Download JSON and save as `credentials.json` in this project directory.

            **2. Ollama Local LLM:**
            - Install [Ollama](https://ollama.com).
            - Run `ollama pull qwen3` (or `ollama pull qwen2.5:1.5b`).
            - Ensure Ollama is running (`ollama serve`).
            """)


def handle_sync_emails():
    """
    Executes the Gmail sync and LangChain classification workflow with real-time feedback.
    """
    progress_placeholder = st.empty()
    status_text = st.empty()
    
    selected_model = st.session_state.get("selected_model", OLLAMA_MODEL)
    max_sync = st.session_state.get("max_emails_per_sync", MAX_EMAILS_PER_SYNC)
    gmail_query = st.session_state.get("gmail_query_filter", "").strip() or None

    with progress_placeholder.container():
        # Step 1: Connect to Gmail
        status_text.info("🔄 **Step 1/5:** Connecting to Gmail API...")
        try:
            service = get_gmail_service(allow_interactive=True)
        except Exception as exc:
            status_text.error(f"❌ Gmail Connection Error: {exc}")
            return

        # Step 2: Fetch recent emails
        q_msg = f" (filter: '{gmail_query}')" if gmail_query else ""
        status_text.info(f"📬 **Step 2/5:** Fetching up to {max_sync} recent emails from Gmail{q_msg}...")
        try:
            recent_emails = get_recent_emails(service, max_results=max_sync, query=gmail_query)
        except Exception as exc:
            status_text.error(f"❌ Email Retrieval Error: {exc}")
            return

        if not recent_emails:
            status_text.warning("No emails retrieved from Gmail.")
            return

        # Step 3: Check database for duplicates
        status_text.info(f"🔍 **Step 3/5:** Checking {len(recent_emails)} retrieved emails against SQLite database for duplicates...")
        candidate_ids = [e["id"] for e in recent_emails]
        unprocessed_ids = db.get_unprocessed_ids(candidate_ids)
        
        new_emails = [e for e in recent_emails if e["id"] in unprocessed_ids]
        skipped_count = len(recent_emails) - len(new_emails)

        if not new_emails:
            status_text.success(f" All {len(recent_emails)} emails are already processed and up to date! (0 new emails).")
            time.sleep(2)
            progress_placeholder.empty()
            status_text.empty()
            st.rerun()
            return

        # Step 4: Initialize LangChain Classifier
        status_text.info(f"🤖 **Step 4/5:** Initializing LangChain classifier with `{selected_model}`...")
        try:
            classifier = EmailClassifier(model=selected_model)
        except Exception as exc:
            status_text.error(f"❌ Classifier Initialization Error: {exc}")
            return

        # Step 5: Classify new emails concurrently using ThreadPoolExecutor
        import concurrent.futures
        total_new = len(new_emails)
        workers_count = st.session_state.get("max_workers", 3)
        progress_bar = st.progress(0.0)
        
        processed_count = 0
        error_count = 0
        completed_count = 0

        def _process_single_email(email_item: dict) -> tuple[dict, EmailClassification, Optional[Exception]]:
            try:
                cl = classifier.classify_email(email_item)
                return (email_item, cl, None)
            except Exception as e:
                fb = EmailClassification(
                    category="NOT_IMPORTANT",
                    priority="LOW",
                    reason=f"Classification fallback: {str(e)[:120]}"
                )
                return (email_item, fb, e)

        status_text.markdown(f"🤖 **Step 5/5:** Processing {total_new} emails using {workers_count} parallel workers...")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers_count) as executor:
            future_to_email = {executor.submit(_process_single_email, e): e for e in new_emails}
            
            for future in concurrent.futures.as_completed(future_to_email):
                completed_count += 1
                email_item, classification, err = future.result()
                
                # Save to database
                db.save_email(email_item, classification)
                
                if err is None:
                    processed_count += 1
                else:
                    error_count += 1

                sub = email_item.get("subject", "No Subject")
                cat_emoji = "🔴" if classification.category == "IMPORTANT" else "⚪"
                status_text.markdown(
                    f"🤖 **Step 5/5:** [{completed_count}/{total_new}] {cat_emoji} Classified: *{html.escape(sub[:45])}...*"
                )
                progress_bar.progress(completed_count / total_new)

        status_text.success(
            f" **Sync Complete!** Processed {processed_count} new emails ({skipped_count} skipped duplicates). Errors: {error_count}"
        )
        time.sleep(2)
        progress_placeholder.empty()
        status_text.empty()
        st.rerun()


def render_stat_cards():
    """Renders top-level metric overview cards."""
    stats = db.get_stats()
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
            <div class="stat-card">
                <div class="stat-val">📧 {stats['total']}</div>
                <div class="stat-lbl">Total Processed</div>
            </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown(f"""
            <div class="stat-card" style="border-top: 4px solid #EF4444;">
                <div class="stat-val" style="color: #DC2626;">🔴 {stats['important']}</div>
                <div class="stat-lbl">Important</div>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
            <div class="stat-card" style="border-top: 4px solid #94A3B8;">
                <div class="stat-val" style="color: #64748B;">⚪ {stats['not_important']}</div>
                <div class="stat-lbl">Not Important</div>
            </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown(f"""
            <div class="stat-card" style="border-top: 4px solid #F59E0B;">
                <div class="stat-val" style="color: #D97706;">⚡ {stats['high_priority']}</div>
                <div class="stat-lbl">High Priority</div>
            </div>
        """, unsafe_allow_html=True)


def render_email_card(email_record: dict):
    """Renders a single styled email card with metadata, AI badge, and reason."""
    category = email_record.get("category", "NOT_IMPORTANT")
    priority = email_record.get("priority", "LOW")
    subject = email_record.get("subject") or "(No Subject)"
    sender = email_record.get("sender") or "Unknown"
    date = email_record.get("date") or "Unknown Date"
    reason = email_record.get("reason") or "No explanation provided."
    body = email_record.get("body") or ""
    rec_id = email_record.get("id")

    is_important = category == "IMPORTANT"
    card_class = "important" if is_important else "not-important"
    cat_badge = (
        '<span class="badge-important">🔴 IMPORTANT</span>'
        if is_important
        else '<span class="badge-not-important">⚪ NOT IMPORTANT</span>'
    )
    prio_badge = (
        '<span class="badge-priority-high">⚡ HIGH PRIORITY</span>'
        if priority == "HIGH"
        else '<span class="badge-priority-low">💤 LOW PRIORITY</span>'
    )

    card_html = f"""
    <div class="email-card {card_class}">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">
            <div>{cat_badge} &nbsp; {prio_badge}</div>
            <span style="font-size: 0.8rem; color: #94A3B8;">{html.escape(date)}</span>
        </div>
        <div class="email-subject">{html.escape(subject)}</div>
        <div class="email-meta"><strong>From:</strong> {html.escape(sender)}</div>
        <div class="reason-box">
            <strong>🤖 AI Reason:</strong> {html.escape(reason)}
        </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)
    
    # Expandable full body & quick actions
    with st.expander("📄 View Full Email Content & Actions"):
        st.text_area("Email Body:", value=body, height=140, disabled=True, key=f"body_{rec_id}")
        col_a, col_b = st.columns([1, 6])
        with col_a:
            if st.button("🗑️ Delete", key=f"del_{rec_id}"):
                db.delete_email(rec_id)
                st.rerun()


def render_manual_tester_tab():
    """Allows manual testing of the LangChain + Ollama classification pipeline with custom text."""
    st.markdown("### 🧪 AI Classification Playground")
    st.caption("Test how LangChain and the local Qwen model classify arbitrary email samples in real-time.")

    selected_model = st.session_state.get("selected_model", OLLAMA_MODEL)
    
    col1, col2 = st.columns(2)
    with col1:
        test_sender = st.text_input("Sender:", value="talent-acquisition@google.com")
        test_subject = st.text_input("Subject:", value="Invitation for Onsite Interview - Software Engineer")
        test_date = st.text_input("Date:", value="27 Sep 2026 10:00 AM")
    
    with col2:
        test_body = st.text_area(
            "Email Body:",
            value="Hi candidate,\n\nWe were impressed by your profile and would love to schedule a technical round for next Tuesday at 2:00 PM EST. Please confirm your availability or reply with your preferred time slots.\n\nBest regards,\nGoogle Talent Team",
            height=130
        )

    if st.button("⚡ Test Classification with LangChain", type="primary"):
        with st.spinner(f"Invoking LangChain ChatPromptTemplate with `{selected_model}`..."):
            try:
                classifier = EmailClassifier(model=selected_model)
                sample_data = {
                    "sender": test_sender,
                    "subject": test_subject,
                    "date": test_date,
                    "body": test_body
                }
                res: EmailClassification = classifier.classify_email(sample_data)
                
                st.success("✅ LangChain Structured Classification Succeeded!")
                
                res_col1, res_col2 = st.columns(2)
                with res_col1:
                    st.metric("Category", res.category)
                    st.metric("Priority", res.priority)
                with res_col2:
                    st.info(f"**AI Reason:**\n\n{res.reason}")
            except Exception as exc:
                st.error(f"❌ Classification Error: {exc}")


def run_dashboard():
    """Main dashboard controller function."""
    st.set_page_config(
        page_title="AI Email Classifier",
        page_icon="📬",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    set_page_styling()
    render_sidebar()

    # Title & Controls Bar
    st.markdown('<div class="main-header">AI Email Classification System</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Automated Gmail triage powered by <strong>LangChain</strong>, <strong>Ollama</strong>, and <strong>Qwen3</strong></div>',
        unsafe_allow_html=True
    )

    # Top Toolbar
    col_sync, col_space = st.columns([2, 5])
    with col_sync:
        if st.button("🔄 Sync Gmail", type="primary", use_container_width=True):
            handle_sync_emails()

    st.markdown("---")

    # Tabs: Email Feed vs Classifier Tester
    tab_feed, tab_tester = st.tabs(["📋 Email Feed & Stats", "🧪 Classifier Playground"])

    with tab_feed:
        # Stat Cards
        render_stat_cards()
        st.markdown("<br>", unsafe_allow_html=True)

        # Filters Row
        col_f1, col_f2, col_f3 = st.columns([2, 2, 4])
        with col_f1:
            category_filter = st.selectbox(
                "Filter by Category:",
                options=["ALL", "IMPORTANT", "NOT_IMPORTANT"],
                index=0
            )
        with col_f2:
            priority_filter = st.selectbox(
                "Filter by Priority:",
                options=["ALL", "HIGH", "LOW"],
                index=0
            )
        with col_f3:
            search_query = st.text_input(
                "🔍 Search (Subject, Sender, Reason, Body):",
                value=""
            )

        # Retrieve filtered emails
        emails_list = db.get_all_emails(
            category_filter=category_filter,
            priority_filter=priority_filter,
            search_query=search_query,
            limit=200
        )

        st.markdown(f"##### Showing {len(emails_list)} emails")

        if not emails_list:
            st.info("No emails found matching the selected filters. Click '🔄 Sync Gmail' above to retrieve your latest emails.")
        else:
            for email_rec in emails_list:
                render_email_card(email_rec)

    with tab_tester:
        render_manual_tester_tab()


if __name__ == "__main__":
    from app.database import init_db
    init_db()
    run_dashboard()
