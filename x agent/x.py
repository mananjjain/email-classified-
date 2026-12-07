import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

current_dir = Path(__file__).resolve().parent
load_dotenv(current_dir / ".env")
load_dotenv(current_dir.parent / ".env")
load_dotenv()

st.set_page_config(
    page_title="Desi Tweet Studio",
    page_icon="✍️",
    layout="centered",
    initial_sidebar_state="expanded",
)

# Custom Modern Twitter/X Electric Blue UI Injection
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Outfit:wght@500;600;700;800&display=swap');

    /* Global Dark Obsidian Theme & Typography Base */
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        background-color: #0B0F17 !important;
        background-image: 
            radial-gradient(at 10% 10%, rgba(29, 155, 240, 0.12) 0px, transparent 50%),
            radial-gradient(at 90% 20%, rgba(6, 182, 212, 0.1) 0px, transparent 50%),
            radial-gradient(at 50% 80%, rgba(99, 102, 241, 0.07) 0px, transparent 50%);
        background-attachment: fixed;
        color: #F8FAFC;
    }

    /* Streamlit Main Container Adjustment */
    .block-container {
        max-width: 860px !important;
        padding-top: 2.5rem !important;
        padding-bottom: 4rem !important;
    }

    /* Hide Default Header Decorators */
    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    /* Hero Section Styling */
    .hero-card {
        position: relative;
        padding: 2.5rem 2rem;
        border-radius: 1.5rem;
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.8), rgba(11, 15, 23, 0.9));
        border: 1px solid rgba(29, 155, 240, 0.2);
        box-shadow: 0 20px 40px -15px rgba(0, 0, 0, 0.6), inset 0 1px 0 rgba(255, 255, 255, 0.1);
        backdrop-filter: blur(16px);
        margin-bottom: 2rem;
        overflow: hidden;
    }

    .hero-card::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: radial-gradient(circle, rgba(29, 155, 240, 0.15) 0%, transparent 60%);
        pointer-events: none;
    }

    .badge-container {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 1rem;
    }

    .eyebrow-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.35rem 0.85rem;
        border-radius: 9999px;
        background: linear-gradient(135deg, rgba(29, 155, 240, 0.15), rgba(6, 182, 212, 0.15));
        border: 1px solid rgba(29, 155, 240, 0.35);
        color: #38BDF8;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }

    .hero-title {
        font-family: 'Outfit', sans-serif;
        font-size: 2.75rem;
        font-weight: 800;
        line-height: 1.15;
        margin: 0 0 0.75rem 0;
        color: #FFFFFF;
        letter-spacing: -0.02em;
    }

    .hero-title span.accent-gradient {
        background: linear-gradient(135deg, #1D9BF0 0%, #00D2FF 50%, #38BDF8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .emoji-icon {
        -webkit-text-fill-color: initial !important;
        background: initial !important;
    }

    .hero-desc {
        color: #94A3B8;
        font-size: 1.05rem;
        line-height: 1.6;
        margin: 0;
        max-width: 620px;
    }

    /* Form Container Styling */
    div[data-testid="stForm"] {
        background: rgba(15, 23, 42, 0.75) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 1.25rem !important;
        padding: 1.75rem !important;
        box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5) !important;
        backdrop-filter: blur(12px) !important;
    }

    /* Streamlit Text Input Field */
    div[data-baseweb="input"] {
        background: rgba(11, 15, 23, 0.85) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 0.75rem !important;
        color: #F8FAFC !important;
        transition: all 0.2s ease-in-out !important;
    }

    div[data-baseweb="input"]:focus-within {
        border-color: #1D9BF0 !important;
        box-shadow: 0 0 0 3px rgba(29, 155, 240, 0.25) !important;
    }

    div[data-baseweb="input"] input {
        color: #F8FAFC !important;
        font-size: 1rem !important;
        padding: 0.75rem 1rem !important;
    }

    /* Labels */
    label[data-testid="stWidgetLabel"] {
        color: #E2E8F0 !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
        margin-bottom: 0.5rem !important;
    }

    /* Primary Form Submit Button */
    div[data-testid="stFormSubmitButton"] > button {
        background: linear-gradient(135deg, #1D9BF0 0%, #0284C7 50%, #00D2FF 100%) !important;
        color: #FFFFFF !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 700 !important;
        font-size: 1.05rem !important;
        letter-spacing: 0.03em !important;
        border: none !important;
        border-radius: 0.75rem !important;
        padding: 0.75rem 1.5rem !important;
        box-shadow: 0 8px 20px -4px rgba(29, 155, 240, 0.45) !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
    }

    div[data-testid="stFormSubmitButton"] > button:hover {
        transform: translateY(-2px) scale(1.01) !important;
        box-shadow: 0 12px 28px -4px rgba(29, 155, 240, 0.65) !important;
        filter: brightness(1.1) !important;
    }

    div[data-testid="stFormSubmitButton"] > button:active {
        transform: translateY(0) scale(0.99) !important;
    }

    /* Sidebar Custom Styling */
    section[data-testid="stSidebar"] {
        background-color: #0A0E17 !important;
        border-right: 1px solid rgba(255, 255, 255, 0.06) !important;
    }

    section[data-testid="stSidebar"] .stMarkdown h3 {
        font-family: 'Outfit', sans-serif;
        color: #F1F5F9;
        font-size: 1.2rem;
        font-weight: 700;
        letter-spacing: -0.01em;
    }

    .status-card {
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(29, 155, 240, 0.2);
        border-radius: 0.75rem;
        padding: 1rem;
        margin-top: 0.5rem;
        margin-bottom: 1rem;
    }

    .status-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #38BDF8;
        box-shadow: 0 0 8px #38BDF8;
        margin-right: 0.4rem;
    }

    /* Subheader Output Styling */
    .stMarkdown h2, .stMarkdown h3 {
        font-family: 'Outfit', sans-serif;
        color: #F8FAFC;
        font-weight: 700;
    }

    /* Output Stream Glass Card */
    div[data-testid="stMarkdownContainer"] p {
        line-height: 1.7;
        color: #E2E8F0;
    }

    /* Spinner & Warnings */
    div[data-testid="stAlert"] {
        background-color: rgba(14, 165, 233, 0.1) !important;
        border: 1px solid rgba(14, 165, 233, 0.3) !important;
        color: #38BDF8 !important;
        border-radius: 0.75rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Hero Header Component
st.markdown(
    """
    <div class="hero-card">
        <div class="badge-container">
            <span class="eyebrow-badge">⚡ AI-Powered Hinglish Studio</span>
        </div>
        <h1 class="hero-title">Desi Tweet <span class="accent-gradient">Studio</span> <span class="emoji-icon">✍️</span></h1>
        <p class="hero-desc">Turn any everyday topic into ten witty, group-chat-ready tweets.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.subheader("About")
    st.write(
        "Generates sarcastic Hinglish tweets with an Ollama model running locally."
    )

    st.markdown(
        """
        <div class="status-card">
            <div style="font-size: 0.85rem; color: #94A3B8; margin-bottom: 0.3rem;">ENGINE STATUS</div>
            <div style="font-weight: 600; font-size: 0.95rem; color: #F1F5F9; display: flex; align-items: center;">
                <span class="status-dot"></span> Gemini Active
            </div>
            <div style="font-size: 0.78rem; color: #64748B; margin-top: 0.4rem;">Model: <code>gemini-2.5-flash</code></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()
    st.caption("Set GOOGLE_API_KEY in .env to generate tweets.")

api_key = os.getenv("GOOGLE_API_KEY", "").strip()
if not api_key:
    st.error("Add GOOGLE_API_KEY to .env before generating tweets.")
    model = None
else:
    model = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
    )
p1 = PromptTemplate(
    template="""Tum ek Indian Twitter comedian ho. Neeche kuch example tweets hain — inki tarah hi likho, bas naya topic ke saath.

EXAMPLES (style reference — don't reuse these, just match the energy):
- "mumbai local mein seat mil jaye toh lagta hai promotion ho gayi"
- "log kya kahenge... arre bhai log toh apni zindagi mein busy hain, chill kar"
- "papa: beta engineering kar lo, stability hai. also papa: naukri chali gayi kya, kya scene hai"
- "shaadi ke rishtey dekhne ka process job interview se zyada strict hai fr"
- "gym join kiya first week: full josh. second week: 'kal se pakka'"
- "diwali pe ghar ki safai aisi hoti hai jaise CBI raid padne wali ho"

Ab topic hai: {topic}

Isi tarah ke 10 tweets likho — desi, sarcastic, Hindi-English mix, chhota aur punchy. Har tweet mein ek alag angle ho (kabhi family, kabhi society, kabhi khud pe joke, kabhi sarcasm, kabhi filmy twist).

RULES:
- Religion, politics, caste, region-fights — bilkul mat chuna
- Har tweet 1-2 lines ka, 150 characters se kam
- Koi bhi do tweets same word ya same structure repeat na karein
- Sirf tweets do, koi extra explanation nahi

FORMAT:
🔥 {topic} — 10 TWEETS

1. [tweet]
2. [tweet]
3. [tweet]
4. [tweet]
5. [tweet]
6. [tweet]
7. [tweet]
8. [tweet]
9. [tweet]
10. [tweet]
""",
    input_variables=["topic"],
)
chain = p1 | model | StrOutputParser() if model is not None else None

with st.form("tweet_generator"):
    topic = st.text_input(
        "What should the tweets be about?",
        placeholder="e.g. Monday mornings, traffic, family weddings",
        max_chars=200,
    )
    submitted = st.form_submit_button(
        "Generate 10 tweets",
        type="primary",
        use_container_width=True,
    )

if submitted:
    if chain is None:
        st.stop()
    if not topic.strip():
        st.warning("Enter a topic to get started.")
    else:
        st.subheader("Your tweets")
        with st.spinner("Writing your tweets..."):
            st.write_stream(chain.stream({"topic": topic.strip()}))
