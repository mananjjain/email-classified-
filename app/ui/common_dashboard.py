"""
OmniAgent Studio - Unified AI Agent Command Center
Integrates LinkedIn Creative Studio, X (Twitter) Studio, and AI Email Classifier into a single cohesive dashboard.
"""

import os
import sys
import html
import io
import json
import re
import uuid
from pathlib import Path
from dotenv import load_dotenv

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load environment variables
load_dotenv(PROJECT_ROOT / "x agent" / ".env")
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv()

import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageColor

# LangChain & Gemini Imports
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

# Email App Imports
from app.config import (
    OLLAMA_MODEL,
    MAX_EMAILS_PER_SYNC,
    has_credentials_file,
    has_token_file,
)
from app.database import db, init_db
from app.gmail.auth import check_auth_status, authenticate_gmail, get_gmail_service, GmailAuthError
from app.gmail.reader import get_recent_emails
from app.ai.classifier import EmailClassifier, ClassificationError
from app.ai.schemas import EmailClassification


# ==============================================================================
# COLOR PALETTE PARSER & LINKEDIN GRAPHIC GENERATOR
# ==============================================================================
def parse_brand_palette(brand_colors: str):
    """Parses color names, hex codes, or descriptions into harmonious RGB tuples."""
    import re
    text = (brand_colors or "").strip().lower()

    if any(k in text for k in ["green", "emerald", "mint", "lime", "forest", "olive"]):
        return {
            "primary": (16, 185, 129),    # Emerald 500
            "accent": (52, 211, 153),     # Emerald 400
            "subtle": (167, 243, 208),    # Emerald 200
            "glow1": (5, 150, 105),
            "glow2": (34, 197, 94),
        }
    if any(k in text for k in ["purple", "violet", "indigo", "lavender", "plum"]):
        return {
            "primary": (124, 58, 237),
            "accent": (168, 85, 247),
            "subtle": (221, 214, 254),
            "glow1": (109, 40, 217),
            "glow2": (192, 132, 252),
        }
    if any(k in text for k in ["orange", "amber", "coral", "peach", "tangerine"]):
        return {
            "primary": (234, 88, 12),
            "accent": (251, 146, 60),
            "subtle": (254, 215, 170),
            "glow1": (194, 65, 12),
            "glow2": (251, 146, 60),
        }
    if any(k in text for k in ["red", "crimson", "ruby", "scarlet", "cherry"]):
        return {
            "primary": (225, 29, 72),
            "accent": (251, 113, 133),
            "subtle": (254, 205, 211),
            "glow1": (190, 18, 60),
            "glow2": (244, 63, 94),
        }
    if any(k in text for k in ["yellow", "gold", "sun", "honey"]):
        return {
            "primary": (217, 119, 6),
            "accent": (250, 204, 21),
            "subtle": (254, 240, 138),
            "glow1": (180, 83, 9),
            "glow2": (253, 224, 71),
        }
    if any(k in text for k in ["teal", "cyan", "aqua", "turquoise"]):
        return {
            "primary": (13, 148, 136),
            "accent": (45, 212, 191),
            "subtle": (153, 246, 228),
            "glow1": (15, 118, 110),
            "glow2": (34, 211, 238),
        }
    if any(k in text for k in ["pink", "magenta", "rose", "fuchsia"]):
        return {
            "primary": (219, 39, 119),
            "accent": (244, 114, 182),
            "subtle": (251, 207, 232),
            "glow1": (190, 24, 93),
            "glow2": (244, 114, 182),
        }

    hex_match = re.search(r"#[0-9a-fA-F]{6}", text)
    if hex_match:
        try:
            rgb = ImageColor.getrgb(hex_match.group(0))
            return {
                "primary": rgb,
                "accent": tuple(min(255, int(c * 1.3 + 30)) for c in rgb),
                "subtle": tuple(min(255, int(c * 0.5 + 130)) for c in rgb),
                "glow1": tuple(max(0, int(c * 0.8)) for c in rgb),
                "glow2": tuple(min(255, int(c * 1.2 + 20)) for c in rgb),
            }
        except Exception:
            pass

    for word in text.split():
        clean_word = word.strip(",;.#")
        try:
            rgb = ImageColor.getrgb(clean_word)
            return {
                "primary": rgb,
                "accent": tuple(min(255, int(c * 1.35 + 25)) for c in rgb),
                "subtle": tuple(min(255, int(c * 0.55 + 120)) for c in rgb),
                "glow1": tuple(max(0, int(c * 0.85)) for c in rgb),
                "glow2": tuple(min(255, int(c * 1.2 + 20)) for c in rgb),
            }
        except Exception:
            continue

    # Default: Classic LinkedIn Electric Cobalt Blue
    return {
        "primary": (10, 102, 194),
        "accent": (56, 189, 248),
        "subtle": (186, 230, 253),
        "glow1": (10, 102, 194),
        "glow2": (14, 165, 233),
    }


def render_linkedin_creative(
    headline: str,
    subheadline: str,
    body_text: str,
    key_points: str,
    brand_name: str,
    cta: str,
    brand_colors: str = "",
    width: int = 1080,
    height: int = 1350,
    visual_style: str = "",
) -> io.BytesIO:
    """Renders a polished, high-resolution LinkedIn creative image canvas dynamically themed with brand colors."""
    w = max(600, min(int(width), 1920))
    h = max(600, min(int(height), 1920))

    palette = parse_brand_palette(brand_colors)
    p_primary = palette["primary"]
    p_accent = palette["accent"]
    p_subtle = palette["subtle"]
    p_glow1 = palette["glow1"]
    p_glow2 = palette["glow2"]

    img = Image.new("RGBA", (w, h), color=(8, 14, 26, 255))
    draw = ImageDraw.Draw(img)

    for r in range(260, 0, -10):
        alpha = int(16 * (1 - r / 260))
        draw.ellipse((-60 - r, -60 - r, 300 + r, 300 + r), fill=(*p_glow1, alpha))

    for r in range(320, 0, -12):
        alpha = int(20 * (1 - r / 320))
        draw.ellipse((w - 200 - r, h - 200 - r, w + 120 + r, h + 120 + r), fill=(*p_glow2, alpha))

    margin = int(min(w, h) * 0.05)
    draw.rounded_rectangle(
        (margin, margin, w - margin, h - margin),
        radius=int(min(w, h) * 0.025),
        outline=(255, 255, 255, 35),
        width=2,
    )

    card_margin = margin + int(min(w, h) * 0.04)
    draw.rounded_rectangle(
        (card_margin, card_margin, w - card_margin, h - card_margin),
        radius=int(min(w, h) * 0.02),
        fill=(15, 23, 42, 190),
        outline=(*p_primary, 90),
        width=2,
    )

    cx = card_margin + int(min(w, h) * 0.05)
    cy = card_margin + int(min(w, h) * 0.05)
    max_text_w = (w - card_margin) - cx - int(min(w, h) * 0.05)

    try:
        font_brand = ImageFont.truetype("arialbd.ttf", int(min(w, h) * 0.026))
        font_badge = ImageFont.truetype("arialbd.ttf", int(min(w, h) * 0.018))
        font_title = ImageFont.truetype("arialbd.ttf", int(min(w, h) * 0.048))
        font_sub = ImageFont.truetype("arial.ttf", int(min(w, h) * 0.025))
        font_body = ImageFont.truetype("arial.ttf", int(min(w, h) * 0.022))
        font_bullet = ImageFont.truetype("arialbd.ttf", int(min(w, h) * 0.022))
        font_cta = ImageFont.truetype("arialbd.ttf", int(min(w, h) * 0.024))
    except Exception:
        font_brand = ImageFont.load_default()
        font_badge = font_brand
        font_title = font_brand
        font_sub = font_brand
        font_body = font_brand
        font_bullet = font_brand
        font_cta = font_brand

    brand_title = (brand_name or "BRAND").upper()
    draw.text((cx, cy), brand_title, fill=(*p_accent, 255), font=font_brand)
    badge_text = "LINKEDIN INSIGHT"
    draw.text((w - card_margin - int(min(w, h) * 0.26), cy + 2), badge_text, fill=(148, 163, 184, 230), font=font_badge)

    cy += int(min(w, h) * 0.065)
    draw.line((cx, cy, cx + int(w * 0.18), cy), fill=(*p_primary, 255), width=3)
    cy += int(min(w, h) * 0.035)

    def wrap_text(text, font, max_width):
        words = text.split()
        lines = []
        current = ""
        for word in words:
            test = f"{current} {word}".strip()
            bbox = draw.textbbox((0, 0), test, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    if headline:
        head_lines = wrap_text(headline, font_title, max_text_w)[:4]
        for line in head_lines:
            draw.text((cx, cy), line, fill=(255, 255, 255, 255), font=font_title)
            bbox = draw.textbbox((cx, cy), line, font=font_title)
            cy += (bbox[3] - bbox[1]) + int(min(w, h) * 0.015)
        cy += int(min(w, h) * 0.02)

    if subheadline and subheadline != "N/A":
        sub_lines = wrap_text(subheadline, font_sub, max_text_w)[:3]
        for line in sub_lines:
            draw.text((cx, cy), line, fill=(*p_subtle, 240), font=font_sub)
            bbox = draw.textbbox((cx, cy), line, font=font_sub)
            cy += (bbox[3] - bbox[1]) + int(min(w, h) * 0.012)
        cy += int(min(w, h) * 0.025)

    if key_points and key_points != "N/A":
        points = [p.strip().lstrip("•-* ") for p in key_points.split("\n") if p.strip()][:4]
        if points:
            box_h = len(points) * int(min(w, h) * 0.046) + int(min(w, h) * 0.03)
            draw.rounded_rectangle(
                (cx, cy, cx + max_text_w, cy + box_h),
                radius=10,
                fill=(11, 19, 38, 220),
                outline=(*p_accent, 60),
                width=1,
            )
            py = cy + int(min(w, h) * 0.018)
            for p in points:
                draw.ellipse(
                    (cx + int(min(w, h) * 0.02), py + int(min(w, h) * 0.007), cx + int(min(w, h) * 0.028), py + int(min(w, h) * 0.015)),
                    fill=(*p_accent, 255),
                )
                wrapped_p = wrap_text(p, font_bullet, max_text_w - int(min(w, h) * 0.06))[:1]
                p_text = wrapped_p[0] if wrapped_p else p
                draw.text((cx + int(min(w, h) * 0.04), py), p_text, fill=(241, 245, 249, 245), font=font_bullet)
                py += int(min(w, h) * 0.044)
            cy += box_h + int(min(w, h) * 0.03)

    if body_text and body_text != "N/A":
        body_lines = wrap_text(body_text, font_body, max_text_w)[:3]
        for line in body_lines:
            draw.text((cx, cy), line, fill=(148, 163, 184, 220), font=font_body)
            bbox = draw.textbbox((cx, cy), line, font=font_body)
            cy += (bbox[3] - bbox[1]) + int(min(w, h) * 0.01)
        cy += int(min(w, h) * 0.02)

    btn_y = h - card_margin - int(min(w, h) * 0.1)
    btn_h = int(min(w, h) * 0.065)
    cta_label = cta if cta and cta != "N/A" else "Read More & Connect →"
    
    c_bbox = draw.textbbox((0, 0), cta_label, font=font_cta)
    txt_w = c_bbox[2] - c_bbox[0]
    txt_h = c_bbox[3] - c_bbox[1]
    btn_w = max(int(max_text_w * 0.45), min(max_text_w, txt_w + int(min(w, h) * 0.08)))
    
    if txt_w > (btn_w - int(min(w, h) * 0.04)) and len(cta_label) > 46:
        cta_label = cta_label[:44] + "…"
        c_bbox = draw.textbbox((0, 0), cta_label, font=font_cta)
        txt_w = c_bbox[2] - c_bbox[0]
        txt_h = c_bbox[3] - c_bbox[1]

    draw.rounded_rectangle((cx, btn_y, cx + btn_w, btn_y + btn_h), radius=int(btn_h * 0.3), fill=(*p_primary, 255))
    draw.text((cx + (btn_w - txt_w) // 2, btn_y + (btn_h - txt_h) // 2 - 2), cta_label, fill=(255, 255, 255, 255), font=font_cta)

    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG", quality=95)
    buf.seek(0)
    return buf


# ==============================================================================
# UI STYLING & COMMON DASHBOARD CORE
# ==============================================================================
def inject_custom_css():
    """Injects sleek dark obsidian glassmorphism design tokens across all agents."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Outfit:wght@500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap');

        /* Dark Obsidian Background */
        html, body, [class*="css"], .stApp {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: #070B13 !important;
            background-image: 
                radial-gradient(at 0% 0%, rgba(10, 102, 194, 0.16) 0px, transparent 50%),
                radial-gradient(at 100% 0%, rgba(29, 155, 240, 0.14) 0px, transparent 45%),
                radial-gradient(at 50% 100%, rgba(79, 70, 229, 0.12) 0px, transparent 55%),
                radial-gradient(at 100% 100%, rgba(16, 185, 129, 0.08) 0px, transparent 40%);
            background-attachment: fixed;
            color: #F8FAFC;
        }

        .block-container {
            max-width: 1350px !important;
            padding-top: 1.5rem !important;
            padding-bottom: 4rem !important;
        }

        /* Top Header Card */
        .omni-hero {
            position: relative;
            padding: 2.2rem 2.6rem;
            border-radius: 1.5rem;
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.88) 0%, rgba(10, 17, 32, 0.95) 50%, rgba(4, 7, 14, 0.92) 100%);
            border: 1px solid rgba(255, 255, 255, 0.1);
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.7), 0 0 40px -10px rgba(10, 102, 194, 0.25);
            backdrop-filter: blur(20px);
            margin-bottom: 1.8rem;
            overflow: hidden;
        }

        .omni-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.35rem 0.9rem;
            border-radius: 9999px;
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.2), rgba(99, 102, 241, 0.18));
            border: 1px solid rgba(56, 189, 248, 0.35);
            color: #38BDF8;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.8rem;
        }

        .omni-title {
            font-family: 'Outfit', sans-serif;
            font-size: 2.8rem;
            font-weight: 800;
            line-height: 1.1;
            margin: 0 0 0.5rem 0;
            color: #FFFFFF;
            letter-spacing: -0.02em;
        }

        .omni-gradient-text {
            background: linear-gradient(135deg, #38BDF8 0%, #818CF8 50%, #34D399 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .omni-desc {
            color: #94A3B8;
            font-size: 1.05rem;
            line-height: 1.6;
            margin: 0;
        }

        /* Agent Channel Badges Bar */
        .agent-pills {
            display: flex;
            gap: 0.8rem;
            margin-top: 1.2rem;
            flex-wrap: wrap;
        }

        .agent-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.4rem 1rem;
            border-radius: 0.75rem;
            font-size: 0.82rem;
            font-weight: 600;
            background: rgba(15, 23, 42, 0.65);
            border: 1px solid rgba(255, 255, 255, 0.08);
            color: #E2E8F0;
        }

        .dot-pulse {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
        }
        .dot-green { background: #10B981; box-shadow: 0 0 8px #10B981; }
        .dot-blue { background: #38BDF8; box-shadow: 0 0 8px #38BDF8; }
        .dot-purple { background: #A855F7; box-shadow: 0 0 8px #A855F7; }

        /* Unified Card Style */
        .glass-box {
            background: rgba(15, 23, 42, 0.7);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 1.1rem;
            padding: 1.5rem;
            backdrop-filter: blur(14px);
            margin-bottom: 1.25rem;
            box-shadow: 0 12px 28px -10px rgba(0, 0, 0, 0.5);
        }

        /* Stat Cards for Email & Overview */
        .omni-stat-card {
            background: rgba(15, 23, 42, 0.8);
            border-radius: 1rem;
            padding: 1.2rem;
            border: 1px solid rgba(255, 255, 255, 0.08);
            text-align: center;
            box-shadow: 0 8px 24px -6px rgba(0, 0, 0, 0.4);
        }
        .omni-stat-val {
            font-family: 'Outfit', sans-serif;
            font-size: 2.2rem;
            font-weight: 800;
            color: #FFFFFF;
        }
        .omni-stat-lbl {
            font-size: 0.8rem;
            font-weight: 700;
            color: #94A3B8;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-top: 0.2rem;
        }

        /* Email Card Styled for Dark Mode */
        .email-card-dark {
            background: rgba(15, 23, 42, 0.75);
            border-radius: 1rem;
            padding: 1.3rem;
            margin-bottom: 1rem;
            border: 1px solid rgba(255, 255, 255, 0.08);
            transition: all 0.2s ease;
        }
        .email-card-dark:hover {
            border-color: rgba(56, 189, 248, 0.3);
            box-shadow: 0 10px 25px -8px rgba(0, 0, 0, 0.6);
        }
        .email-card-dark.important {
            border-left: 5px solid #EF4444;
        }
        .email-card-dark.not-important {
            border-left: 5px solid #64748B;
        }

        /* Tweet Card */
        .tweet-card {
            background: rgba(11, 15, 25, 0.85);
            border: 1px solid rgba(29, 155, 240, 0.25);
            border-radius: 0.85rem;
            padding: 1.1rem 1.3rem;
            margin-bottom: 0.85rem;
            color: #F8FAFC;
            font-size: 1.02rem;
            line-height: 1.6;
        }

        /* Streamlit Tabs Customization */
        div[data-baseweb="tab-list"] {
            gap: 0.5rem;
            background: rgba(15, 23, 42, 0.6);
            padding: 0.5rem;
            border-radius: 0.9rem;
            border: 1px solid rgba(255, 255, 255, 0.06);
            margin-bottom: 1.5rem;
        }

        div[data-baseweb="tab"] {
            border-radius: 0.65rem !important;
            padding: 0.6rem 1.3rem !important;
            font-family: 'Outfit', sans-serif !important;
            font-weight: 700 !important;
            font-size: 0.95rem !important;
            color: #94A3B8 !important;
            border: none !important;
        }

        div[data-baseweb="tab"][aria-selected="true"] {
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.25), rgba(99, 102, 241, 0.25)) !important;
            color: #FFFFFF !important;
            border: 1px solid rgba(56, 189, 248, 0.4) !important;
        }

        /* Input styling */
        div[data-baseweb="input"] input, div[data-baseweb="textarea"] textarea {
            color: #F8FAFC !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# SECTION: EMAIL HUB RENDERER
# ==============================================================================
def classify_email_json_payload(email_item: dict) -> dict:
    """Classifies a single email dict using Gemini 2.5 Flash / Ollama with robust JSON parsing."""
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()

    # 1. Try Gemini 2.5 Flash (high speed, structured, works without local Ollama daemon)
    if api_key:
        try:
            llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=api_key)
            prompt = f"""You are an enterprise AI email classification engine.
Analyze this email and classify it strictly:
- category: exactly "IMPORTANT" or "NOT_IMPORTANT" (IMPORTANT if work-related, interview, client inquiry, urgent personal, security alert, financial/bill invoice, or action required; NOT_IMPORTANT if marketing promotion, bulk newsletter, spam, receipt, or social notification)
- priority: exactly "HIGH" or "LOW" (HIGH if urgent, time-sensitive, deadline, or immediate attention needed; LOW otherwise)
- reason: concise 1-2 sentence explanation justifying your decision.

Email Details:
Sender: {email_item.get('sender', 'Unknown')}
Subject: {email_item.get('subject', '(No Subject)')}
Date: {email_item.get('date', 'Unknown Date')}
Body: {email_item.get('body', '')[:600]}

Respond ONLY with a valid JSON object with keys: "category", "priority", "reason". No markdown backticks.
"""
            raw = llm.invoke(prompt).content.strip()
            if raw.startswith("```"):
                raw = re.sub(r"^```(?:json)?\s*", "", raw)
                raw = re.sub(r"\s*```$", "", raw)
            parsed = json.loads(raw)
            return {
                "category": parsed.get("category", "NOT_IMPORTANT").upper(),
                "priority": parsed.get("priority", "LOW").upper(),
                "reason": parsed.get("reason", "Classified by Gemini AI."),
                "engine": "Gemini 2.5 Flash",
            }
        except Exception:
            pass

    # 2. Try Ollama fallback
    try:
        classifier = EmailClassifier()
        res = classifier.classify_email(email_item)
        return {
            "category": res.category,
            "priority": res.priority,
            "reason": res.reason,
            "engine": "Ollama (Qwen)",
        }
    except Exception as exc:
        return {
            "category": "NOT_IMPORTANT",
            "priority": "LOW",
            "reason": f"Fallback rule evaluation: {str(exc)}",
            "engine": "Rule Fallback",
        }


def render_email_hub():
    """Renders the AI Email Classifier Hub with both live Gmail Sync and Direct JSON Input."""
    st.markdown("### 📧 AI Email Classification Hub")
    st.caption("Sync recent Gmail threads, or directly input custom JSON payloads to test and classify emails in real-time.")

    tab_inbox, tab_json = st.tabs([
        "📥 Live Inbox & Sync Feed",
        "🧪 Direct JSON Input & API Sandbox",
    ])

    with tab_inbox:
        # Top Toolbar
        col_sync, col_status = st.columns([1.5, 4.5])
        with col_sync:
            if st.button("🔄 Sync Recent Emails", type="primary", use_container_width=True):
                with st.spinner("Connecting to Gmail API & classifying..."):
                    try:
                        auth_stat = check_auth_status()
                        if not auth_stat.get("authenticated", False):
                            st.info("Initiating Google OAuth authentication flow...")
                            authenticate_gmail()
                        service = get_gmail_service()
                        raw_emails = get_recent_emails(service=service, max_results=MAX_EMAILS_PER_SYNC)
                        if not raw_emails:
                            st.info("No unread or recent emails found to sync.")
                        else:
                            classifier = EmailClassifier()
                            new_count = 0
                            for email_data in raw_emails:
                                if db.email_exists(email_data.get("id")):
                                    continue
                                try:
                                    classification = classifier.classify_email(email_data)
                                    db.save_email(
                                        email_id=email_data.get("id"),
                                        sender=email_data.get("sender"),
                                        subject=email_data.get("subject"),
                                        date=email_data.get("date"),
                                        body=email_data.get("body"),
                                        category=classification.category,
                                        priority=classification.priority,
                                        reason=classification.reason,
                                    )
                                    new_count += 1
                                except Exception as cls_err:
                                    db.save_email(
                                        email_id=email_data.get("id"),
                                        sender=email_data.get("sender"),
                                        subject=email_data.get("subject"),
                                        date=email_data.get("date"),
                                        body=email_data.get("body"),
                                        category="NOT_IMPORTANT",
                                        priority="LOW",
                                        reason=f"Classification fallback: {str(cls_err)}",
                                    )
                                    new_count += 1
                            st.success(f"✅ Successfully synced and classified {new_count} emails!")
                            st.rerun()
                    except Exception as sync_err:
                        st.error(f"Sync failed: {str(sync_err)}")

        with col_status:
            auth_stat = check_auth_status()
            auth_badge = "🟢 Gmail OAuth Authenticated" if auth_stat.get("authenticated") else "⚪ OAuth Credentials Pending"
            st.markdown(f"<div style='padding-top: 0.6rem; color: #94A3B8; font-size: 0.9rem;'>{auth_badge} &nbsp;|&nbsp; Database: <code>emails.db</code></div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Live Stats Cards
        try:
            stats = db.get_classification_stats()
        except Exception:
            stats = {"total": 0, "important": 0, "not_important": 0, "high_priority": 0}

        s1, s2, s3, s4 = st.columns(4)
        with s1:
            st.markdown(f"""
                <div class="omni-stat-card" style="border-top: 4px solid #38BDF8;">
                    <div class="omni-stat-val">{stats['total']}</div>
                    <div class="omni-stat-lbl">Total Inbox</div>
                </div>
            """, unsafe_allow_html=True)
        with s2:
            st.markdown(f"""
                <div class="omni-stat-card" style="border-top: 4px solid #EF4444;">
                    <div class="omni-stat-val" style="color: #F87171;">{stats['important']}</div>
                    <div class="omni-stat-lbl">Important</div>
                </div>
            """, unsafe_allow_html=True)
        with s3:
            st.markdown(f"""
                <div class="omni-stat-card" style="border-top: 4px solid #F59E0B;">
                    <div class="omni-stat-val" style="color: #FBBF24;">{stats['high_priority']}</div>
                    <div class="omni-stat-lbl">High Priority</div>
                </div>
            """, unsafe_allow_html=True)
        with s4:
            st.markdown(f"""
                <div class="omni-stat-card" style="border-top: 4px solid #64748B;">
                    <div class="omni-stat-val" style="color: #94A3B8;">{stats['not_important']}</div>
                    <div class="omni-stat-lbl">Not Important</div>
                </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Filter Controls
        f_col1, f_col2, f_col3 = st.columns([1.5, 1.5, 3])
        with f_col1:
            category_filter = st.selectbox("Category Filter:", ["ALL", "IMPORTANT", "NOT_IMPORTANT"], index=0, key="e_cat_f")
        with f_col2:
            priority_filter = st.selectbox("Priority Filter:", ["ALL", "HIGH", "LOW"], index=0, key="e_prio_f")
        with f_col3:
            search_query = st.text_input("🔍 Search Emails (Subject, Sender, Reason):", value="", key="e_srch")

        try:
            emails_list = db.get_all_emails(
                category_filter=category_filter,
                priority_filter=priority_filter,
                search_query=search_query,
                limit=150,
            )
        except Exception:
            emails_list = []

        st.markdown(f"##### Showing {len(emails_list)} emails")

        if not emails_list:
            st.info("No emails found matching your filters. Click '🔄 Sync Recent Emails' above or switch to the 'Direct JSON Input' tab.")
        else:
            for email_rec in emails_list:
                is_imp = email_rec.get("category") == "IMPORTANT"
                is_high = email_rec.get("priority") == "HIGH"
                card_class = "important" if is_imp else "not-important"
                
                badge_cat = '<span style="background: rgba(239, 68, 68, 0.2); color: #F87171; padding: 0.2rem 0.6rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 700;">🔴 IMPORTANT</span>' if is_imp else '<span style="background: rgba(148, 163, 184, 0.2); color: #94A3B8; padding: 0.2rem 0.6rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 700;">⚪ NOT IMPORTANT</span>'
                badge_prio = '<span style="background: rgba(245, 158, 11, 0.2); color: #FBBF24; padding: 0.2rem 0.6rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 700;">⚡ HIGH PRIO</span>' if is_high else '<span style="background: rgba(148, 163, 184, 0.15); color: #94A3B8; padding: 0.2rem 0.6rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 700;">💤 LOW PRIO</span>'

                card_html = f"""
                <div class="email-card-dark {card_class}">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                        <div>{badge_cat} &nbsp; {badge_prio}</div>
                        <span style="font-size: 0.8rem; color: #94A3B8;">{html.escape(email_rec.get('date') or '')}</span>
                    </div>
                    <div style="font-size: 1.15rem; font-weight: 700; color: #FFFFFF; margin-bottom: 0.3rem;">{html.escape(email_rec.get('subject') or '(No Subject)')}</div>
                    <div style="font-size: 0.88rem; color: #94A3B8; margin-bottom: 0.6rem;"><strong>From:</strong> {html.escape(email_rec.get('sender') or 'Unknown')}</div>
                    <div style="background: rgba(0, 0, 0, 0.3); border-radius: 0.5rem; padding: 0.6rem 0.9rem; font-size: 0.88rem; color: #CBD5E1; border: 1px solid rgba(255, 255, 255, 0.05);">
                        <strong>🤖 AI Classification Reason:</strong> {html.escape(email_rec.get('reason') or 'No reason provided')}
                    </div>
                </div>
                """
                st.markdown(card_html, unsafe_allow_html=True)
                with st.expander(f"📄 View Body / Delete ({email_rec.get('id')})"):
                    st.text_area("Body:", value=email_rec.get("body") or "", height=120, disabled=True, key=f"e_body_{email_rec.get('id')}")
                    if st.button("🗑️ Delete Email", key=f"del_e_{email_rec.get('id')}"):
                        db.delete_email(email_rec.get("id"))
                        st.rerun()

    with tab_json:
        st.markdown("#### 🧪 Direct JSON Email Input & API Sandbox")
        st.caption("Input a single email JSON object or an array `[...]` of multiple emails. Anyone can classify emails without needing Google OAuth.")

        example_job = {
            "sender": "recruiter@google.com",
            "subject": "Invitation for Onsite Technical Interview - Software Engineer",
            "date": "14 Oct 2026, 11:30 AM",
            "body": "Hi candidate,\n\nWe were impressed by your background and would love to schedule you for the onsite technical interview loop next Tuesday at 2:00 PM EST. Please confirm your availability or propose alternate slots.\n\nBest regards,\nGoogle Talent Team"
        }
        example_security = {
            "sender": "no-reply@chase.com",
            "subject": "URGENT: Suspicious Account Login Detected",
            "date": "14 Oct 2026, 09:15 AM",
            "body": "We detected an unauthorized sign-in attempt from an unrecognized IP address in Bucharest, Romania. Please review your account activity immediately or verify your identity to prevent temporary account suspension."
        }
        example_promo = {
            "sender": "deals@fastfashion.com",
            "subject": "⚡ 50% OFF Weekend Flash Sale Ends Tonight!",
            "date": "14 Oct 2026, 08:00 AM",
            "body": "Don't miss our biggest sale of the season! Use promo code FLASH50 at checkout to save up to 50% on all new arrivals. Free worldwide shipping on orders over $50. Unsubscribe here."
        }
        example_batch = [example_job, example_security, example_promo]

        st.markdown("##### ⚡ Quick Example Templates")
        b_c1, b_c2, b_c3, b_c4 = st.columns(4)
        if b_c1.button("💼 Job / Interview Invite", use_container_width=True):
            st.session_state["json_email_input"] = json.dumps(example_job, indent=2)
        if b_c2.button("🚨 Security Alert (High Prio)", use_container_width=True):
            st.session_state["json_email_input"] = json.dumps(example_security, indent=2)
        if b_c3.button("🛍️ Promotional Marketing", use_container_width=True):
            st.session_state["json_email_input"] = json.dumps(example_promo, indent=2)
        if b_c4.button("📦 Batch Array (3 Emails)", use_container_width=True):
            st.session_state["json_email_input"] = json.dumps(example_batch, indent=2)

        uploaded_file = st.file_uploader("Or Upload a .json File:", type=["json"], key="json_uploader")
        if uploaded_file is not None:
            try:
                st.session_state["json_email_input"] = uploaded_file.read().decode("utf-8")
                st.success("Uploaded file content loaded into editor below!")
            except Exception as up_err:
                st.error(f"Failed to read JSON file: {str(up_err)}")

        default_json_val = st.session_state.get("json_email_input", json.dumps(example_job, indent=2))
        
        json_text = st.text_area(
            "Paste JSON Payload (Object or Array):",
            value=default_json_val,
            height=220,
            key="json_editor_area",
            help="Expected keys: sender, subject, date (optional), body"
        )

        opt_c1, opt_c2 = st.columns([2, 1])
        with opt_c1:
            save_to_db = st.checkbox(
                "💾 Save classified email(s) into database (emails.db)",
                value=False,
                help="If checked, the classified emails will also appear in the 'Live Inbox & Sync Feed' tab"
            )
        with opt_c2:
            st.markdown("<div style='text-align: right; color: #94A3B8; font-size: 0.85rem; padding-top: 0.3rem;'>Engine: <code>Gemini 2.5 Flash / Ollama</code></div>", unsafe_allow_html=True)

        if st.button("⚡ Classify JSON Email(s)", type="primary", use_container_width=True):
            try:
                data = json.loads(json_text)
            except Exception as parse_err:
                st.error(f"❌ Invalid JSON format: {str(parse_err)}")
                data = None

            if data is not None:
                email_items = data if isinstance(data, list) else [data]
                
                with st.spinner(f"Classifying {len(email_items)} email(s) with AI triage engine..."):
                    results = []
                    for idx, item in enumerate(email_items):
                        cls_res = classify_email_json_payload(item)
                        result_record = {
                            "id": item.get("id") or f"json_{uuid.uuid4().hex[:8]}",
                            "sender": item.get("sender", "Unknown Sender"),
                            "subject": item.get("subject", "(No Subject)"),
                            "date": item.get("date", "Direct JSON Input"),
                            "body": item.get("body", ""),
                            "category": cls_res["category"],
                            "priority": cls_res["priority"],
                            "reason": cls_res["reason"],
                            "engine": cls_res["engine"],
                        }
                        results.append(result_record)

                        if save_to_db:
                            db.save_email(
                                email_id=result_record["id"],
                                sender=result_record["sender"],
                                subject=result_record["subject"],
                                date=result_record["date"],
                                body=result_record["body"],
                                category=result_record["category"],
                                priority=result_record["priority"],
                                reason=result_record["reason"],
                            )

                    st.success(f"✅ Successfully classified {len(results)} email(s)! Engine: {results[0]['engine']}")

                    # Display Classified Cards
                    for r in results:
                        is_imp = r["category"] == "IMPORTANT"
                        is_high = r["priority"] == "HIGH"
                        card_class = "important" if is_imp else "not-important"
                        b_cat = '<span style="background: rgba(239, 68, 68, 0.2); color: #F87171; padding: 0.2rem 0.6rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 700;">🔴 IMPORTANT</span>' if is_imp else '<span style="background: rgba(148, 163, 184, 0.2); color: #94A3B8; padding: 0.2rem 0.6rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 700;">⚪ NOT IMPORTANT</span>'
                        b_prio = '<span style="background: rgba(245, 158, 11, 0.2); color: #FBBF24; padding: 0.2rem 0.6rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 700;">⚡ HIGH PRIO</span>' if is_high else '<span style="background: rgba(148, 163, 184, 0.15); color: #94A3B8; padding: 0.2rem 0.6rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 700;">💤 LOW PRIO</span>'

                        st.markdown(
                            f"""
                            <div class="email-card-dark {card_class}">
                                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                                    <div>{b_cat} &nbsp; {b_prio}</div>
                                    <span style="font-size: 0.8rem; color: #94A3B8;">{html.escape(r['date'])}</span>
                                </div>
                                <div style="font-size: 1.15rem; font-weight: 700; color: #FFFFFF; margin-bottom: 0.3rem;">{html.escape(r['subject'])}</div>
                                <div style="font-size: 0.88rem; color: #94A3B8; margin-bottom: 0.6rem;"><strong>From:</strong> {html.escape(r['sender'])}</div>
                                <div style="background: rgba(0, 0, 0, 0.3); border-radius: 0.5rem; padding: 0.6rem 0.9rem; font-size: 0.88rem; color: #CBD5E1; border: 1px solid rgba(255, 255, 255, 0.05);">
                                    <strong>🤖 AI Classification Reason:</strong> {html.escape(r['reason'])}
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                    # Exportable JSON Output
                    st.markdown("##### 📤 Classified JSON Response (API Output):")
                    output_export = results if isinstance(data, list) else results[0]
                    st.json(output_export)
                    st.caption("You can copy this structured JSON output or integrate it with external applications and webhooks.")


# ==============================================================================
# SECTION: LINKEDIN AGENT RENDERER
# ==============================================================================
def render_linkedin_hub():
    """Renders the LinkedIn Creative Studio Pro within the unified dashboard."""
    st.markdown("### 💼 LinkedIn Creative Studio Pro")
    st.caption("Design publication-ready feed graphics with dynamic brand colors and instant high-resolution PNG export.")

    presets = {
        "Strategic Leadership Hiring Banner": {
            "headline": "hire it head",
            "subheadline": "Join our founding research team pushing the boundaries of multimodal intelligence in San Francisco & Remote.",
            "brand": "AURA LABS",
            "cta": "Explore Open Roles & Apply directly: auralabs.ai/careers",
            "bullets": "• Top 1% competitive equity & compensation\n• Unlimited compute cluster access (H100/H200 tier)\n• Fully remote-friendly or SF HQ\n• Comprehensive health, wellness & annual offsite stipend",
            "body": "We are a high-density team of engineers and scientists backed by top tier-1 funds. If you obsess over low-latency inference, model safety, and autonomous systems, your highest-impact work starts here.",
            "colors": "green",
            "width": 1080,
            "height": 1350,
        },
        "Thought Leadership & AI Insights": {
            "headline": "Scaling Autonomous Multi-Agent Workflows",
            "subheadline": "Why monolithic architectures fail and how distributed specialist agents dominate production systems in 2026.",
            "brand": "NEXUS AI",
            "cta": "Read the Full Whitepaper →",
            "bullets": "• 4.2x latency improvement with task delegation\n• Deterministic fallbacks preventing cascade errors\n• Zero-overhead local LLM orchestrations",
            "body": "Modern enterprise automation demands specialized routing rather than one oversized model. Here is our practical architecture blueprint for high-throughput production workloads.",
            "colors": "emerald",
            "width": 1080,
            "height": 1350,
        },
        "Product Launch & Feature Announcement": {
            "headline": "Introducing OmniAgent Engine v3",
            "subheadline": "The fastest multimodal orchestration platform built for high-performance enterprise automation.",
            "brand": "APEX SYSTEMS",
            "cta": "Get Early Access Today →",
            "bullets": "• Sub-10ms response latency\n• Native cross-platform connectors\n• End-to-end telemetry and observability",
            "body": "After 8 months of deep engineering with 50+ pilot teams, we are opening public access to the next generation of our enterprise agent workflow engine.",
            "colors": "#10B981",
            "width": 1200,
            "height": 627,
        },
    }

    selected_preset_name = st.selectbox("Choose a Creative Template Preset:", list(presets.keys()), index=0)
    preset = presets[selected_preset_name]

    with st.form("linkedin_form"):
        col1, col2 = st.columns(2)
        with col1:
            brand_name = st.text_input("Brand Name / Wordmark:", value=preset["brand"])
            headline = st.text_input("Main Headline (Prominent):", value=preset["headline"])
            subheadline = st.text_area("Subheadline / Context Hook:", value=preset["subheadline"], height=80)
            key_points = st.text_area("Key Points / Bullet Highlights (one per line):", value=preset["bullets"], height=120)

        with col2:
            brand_colors = st.text_input("Brand Color Palette (e.g. green, purple, orange, #10B981):", value=preset["colors"])
            cta = st.text_input("Call to Action (CTA Button):", value=preset["cta"])
            body_text = st.text_area("Supporting Narrative / Body Text:", value=preset["body"], height=100)
            
            res_col1, res_col2 = st.columns(2)
            with res_col1:
                width = st.number_input("Canvas Width (px):", min_value=600, max_value=1920, value=preset["width"], step=10)
            with res_col2:
                height = st.number_input("Canvas Height (px):", min_value=600, max_value=1920, value=preset["height"], step=10)

        submitted = st.form_submit_button("⚡ Generate Art-Directed LinkedIn Graphic", type="primary", use_container_width=True)

    if submitted or "last_linkedin_graphic" in st.session_state:
        if submitted:
            with st.spinner("Rendering custom branded graphic canvas..."):
                try:
                    img_bytes = render_linkedin_creative(
                        headline=headline.strip(),
                        subheadline=subheadline.strip(),
                        body_text=body_text.strip(),
                        key_points=key_points.strip(),
                        brand_name=brand_name.strip(),
                        cta=cta.strip(),
                        brand_colors=brand_colors.strip(),
                        width=width,
                        height=height,
                    )
                    st.session_state["last_linkedin_graphic"] = img_bytes
                    st.session_state["last_linkedin_info"] = {
                        "width": width,
                        "height": height,
                        "brand": brand_name,
                        "colors": brand_colors,
                    }
                except Exception as err:
                    st.error(f"Failed to generate graphic: {str(err)}")

        if "last_linkedin_graphic" in st.session_state:
            g_bytes = st.session_state["last_linkedin_graphic"]
            g_info = st.session_state.get("last_linkedin_info", {"width": 1080, "height": 1350, "colors": "green"})

            st.markdown("### 🖼️ Finished Publication-Ready Creative Canvas")
            col_img, col_specs = st.columns([1.2, 0.8], gap="large")
            with col_img:
                st.image(g_bytes, caption=f"LinkedIn Feed ({g_info['width']}x{g_info['height']} px) - Theme: {g_info['colors']}", use_container_width=True)
                st.download_button(
                    label="⬇️ Download High-Res Graphic (PNG)",
                    data=g_bytes.getvalue(),
                    file_name=f"linkedin_{g_info['brand'].lower()}_{g_info['width']}x{g_info['height']}.png",
                    mime="image/png",
                    type="primary",
                    use_container_width=True,
                )
            with col_specs:
                st.markdown(
                    f"""
                    <div style="background: rgba(15, 23, 42, 0.7); padding: 1.4rem; border-radius: 1rem; border: 1px solid rgba(56, 189, 248, 0.2);">
                        <h4 style="margin: 0 0 0.8rem 0; color: #38BDF8; font-size: 1.1rem;">📐 Asset Specifications</h4>
                        <ul style="color: #CBD5E1; font-size: 0.92rem; line-height: 1.9; padding-left: 1.2rem; margin: 0;">
                            <li><strong>Resolution:</strong> {g_info['width']} x {g_info['height']} px</li>
                            <li><strong>Format:</strong> High-Resolution PNG (feed ready)</li>
                            <li><strong>Brand Palette:</strong> <code>{g_info['colors']}</code></li>
                            <li><strong>CTA Optimization:</strong> Auto-padded responsive label</li>
                            <li><strong>Safe Margins:</strong> 5% outer glassmorphic padding</li>
                        </ul>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.success("✅ Creative Ready! Download your asset directly or tweak settings in the form above.")


# ==============================================================================
# SECTION: X (TWITTER) AGENT RENDERER
# ==============================================================================
def render_x_hub():
    """Renders the X (Twitter) Viral Tweet & Thread Studio within the unified dashboard."""
    st.markdown("### 🐦 X (Twitter) Desi Viral Tweet Studio")
    st.caption("Generate witty, high-engagement Hinglish tweets and punchy takes powered by Gemini AI.")

    col_quick, col_input = st.columns([1, 2.5])
    
    with col_quick:
        st.markdown("##### 💡 Popular Inspiration Topics")
        quick_topics = [
            "Monday Morning Blues",
            "Engineering vs Management",
            "Bangalore Traffic & Auto Drivers",
            "AI Hype vs Everyday Reality",
            "Gym Resolutions in Week 2",
            "Indian Family Group Chats",
        ]
        chosen_topic = None
        for q in quick_topics:
            if st.button(f"👉 {q}", key=f"q_{q}", use_container_width=True):
                chosen_topic = q

    with col_input:
        default_topic = chosen_topic or "Monday Morning Meetings"
        user_topic = st.text_input(
            "What should the tweets be about?",
            value=default_topic,
            placeholder="e.g. Bangalore startup culture, remote work excuses...",
            max_chars=200,
            key="x_topic_input",
        )
        
        t_col1, t_col2 = st.columns(2)
        with t_col1:
            tweet_count = st.slider("Number of Tweets:", min_value=3, max_value=10, value=5)
        with t_col2:
            tone = st.selectbox("Tone / Flavour:", ["Desi Sarcastic & Witty (Hinglish)", "Punchy Tech Founder", "Relatable Comedy"])

        generate_x = st.button("🔥 Generate Viral Tweets", type="primary", use_container_width=True)

    if generate_x and user_topic.strip():
        st.markdown("---")
        st.markdown(f"#### 🔥 Viral Takes for: *{html.escape(user_topic)}*")

        with st.spinner("Brainstorming punchy tweets with Gemini..."):
            try:
                api_key = os.getenv("GOOGLE_API_KEY", "").strip()
                if not api_key:
                    st.error("No GOOGLE_API_KEY detected in environment. Please add it to .env.")
                    return

                llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=api_key)
                
                prompt_tpl = PromptTemplate(
                    template="""Tum ek Twitter viral content creator aur comedian ho.
Topic hai: {topic}
Tone: {tone}

Is topic pe exactly {count} tweets likho.
RULES:
- Chhota, punchy, witty aur relatable hona chahiye (1-2 lines per tweet).
- Emojis strategically use karo.
- Har tweet alag angle pe ho.
- Output directly formatted numbered list mein do (1., 2., 3., etc.). Koi unnecessary intro ya disclaimer mat do.
""",
                    input_variables=["topic", "tone", "count"],
                )
                chain = prompt_tpl | llm | StrOutputParser()
                output_text = chain.invoke({
                    "topic": user_topic.strip(),
                    "tone": tone,
                    "count": str(tweet_count),
                })

                lines = [l.strip() for l in output_text.split("\n") if l.strip()]
                for line in lines:
                    if line[0].isdigit() or line.startswith("-") or line.startswith("•"):
                        clean_tweet = line.lstrip("0123456789.-•* ")
                        st.markdown(
                            f"""
                            <div class="tweet-card">
                                💬 <strong>{html.escape(clean_tweet)}</strong>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(f"<div class='tweet-card'>{html.escape(line)}</div>", unsafe_allow_html=True)

                st.success(f"✅ Generated {tweet_count} viral tweets! Copy and post directly to X.")
            except Exception as x_err:
                st.error(f"Tweet generation failed: {str(x_err)}")


# ==============================================================================
# SECTION: UNIFIED OVERVIEW
# ==============================================================================
def render_overview():
    """Renders the executive summary and quick navigation across all 3 agents."""
    st.markdown("### 📊  Overview")
    st.caption("Active status, connected channels, and unified telemetry across your AI agent suite.")

    o1, o2, o3 = st.columns(3)
    with o1:
        st.markdown(
            """
            <div class="glass-box" style="border-top: 4px solid #10B981;">
                <div style="font-size: 1.4rem; font-weight: 700; color: #FFFFFF; margin-bottom: 0.4rem;">💼 LinkedIn Agent</div>
                <div style="font-size: 0.88rem; color: #94A3B8; margin-bottom: 0.8rem;">Publication-Ready Creative Studio</div>
                <span class="agent-pill"><span class="dot-pulse dot-green"></span> Engine Active</span>
                <p style="font-size: 0.85rem; color: #CBD5E1; margin-top: 0.8rem;">
                    Generates feed-ready graphics with custom brand palettes (Green, Emerald, Hex), typography hierarchy, and instant PNG downloads.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with o2:
        st.markdown(
            """
            <div class="glass-box" style="border-top: 4px solid #38BDF8;">
                <div style="font-size: 1.4rem; font-weight: 700; color: #FFFFFF; margin-bottom: 0.4rem;">🐦 X (Twitter) Agent</div>
                <div style="font-size: 0.88rem; color: #94A3B8; margin-bottom: 0.8rem;">Desi Viral Tweet & Thread Generator</div>
                <span class="agent-pill"><span class="dot-pulse dot-blue"></span> Gemini 2.5 Flash</span>
                <p style="font-size: 0.85rem; color: #CBD5E1; margin-top: 0.8rem;">
                    Produces witty, sarcastic Hinglish takes, startup memes, and thought-leadership threads with one click.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with o3:
        st.markdown(
            """
            <div class="glass-box" style="border-top: 4px solid #818CF8;">
                <div style="font-size: 1.4rem; font-weight: 700; color: #FFFFFF; margin-bottom: 0.4rem;">📧 Email Classifier Hub</div>
                <div style="font-size: 0.88rem; color: #94A3B8; margin-bottom: 0.8rem;">Automated Inbox Triage & Reasoning</div>
                <span class="agent-pill"><span class="dot-pulse dot-purple"></span> SQLite & Gmail Sync</span>
                <p style="font-size: 0.85rem; color: #CBD5E1; margin-top: 0.8rem;">
                    Monitors Gmail inbox, categorizes Important vs Not Important, assigns priorities, and stores full audit trails in <code>emails.db</code>.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.info("💡 **Tip:** Switch tabs above to access **LinkedIn Creative Studio**, **X Viral Tweet Studio**, or **Email Classification Hub**!")


# ==============================================================================
# MAIN APPLICATION RUNNER
# ==============================================================================
def run_common_dashboard():
    """Main entrypoint for the unified dashboard application."""
    st.set_page_config(
        page_title="OmniAgent Studio - Unified Dashboard",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    inject_custom_css()

    # Hero Banner
    st.markdown(
        """
        <div class="omni-hero">
            <div class="omni-badge">⚡ OmniAgent Unified Command Center</div>
            <h1 class="omni-title">Social & Communication <span class="omni-gradient-text">AI Agents</span></h1>
            <p class="omni-desc">Single unified dashboard managing your LinkedIn Content Engine, X Viral Studio, and AI Email Classifier.</p>
            <div class="agent-pills">
                <span class="agent-pill"><span class="dot-pulse dot-green"></span> LinkedIn Creative Studio</span>
                <span class="agent-pill"><span class="dot-pulse dot-blue"></span> X (Twitter) Studio</span>
                <span class="agent-pill"><span class="dot-pulse dot-purple"></span> Gmail Classifier Hub</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Segmented Tabs for All Agents
    tab_overview, tab_linkedin, tab_x, tab_email = st.tabs([
        "📊  Overview",
        "💼 LinkedIn Creative Studio",
        "🐦 X (Twitter) Studio",
        "📧 AI Email Classifier",
    ])

    with tab_overview:
        render_overview()

    with tab_linkedin:
        render_linkedin_hub()

    with tab_x:
        render_x_hub()

    with tab_email:
        render_email_hub()


if __name__ == "__main__":
    init_db()
    run_common_dashboard()
