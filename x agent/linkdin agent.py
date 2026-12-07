import os
import sys
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv

# Ensure environment variables are loaded from all potential locations
current_dir = Path(__file__).resolve().parent
load_dotenv(current_dir / ".env")
load_dotenv(current_dir.parent / ".env")
load_dotenv()

from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import StrOutputParser

# Default Model & Prompt Configuration
DEFAULT_MODEL = "gemini-2.5-flash"
FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-2.5-flash-lite",
    "gemini-flash-latest",
    "gemini-pro-latest",
]

api_key = os.getenv("GOOGLE_API_KEY", "").strip()

# Prompt Template definition
p1 = PromptTemplate(
    template="""# PREMIUM LINKEDIN CREATIVE GENERATION SYSTEM

## ROLE
Act as an expert graphic designer, creative director, brand strategist, and commercial advertising art director.

## INPUT DATA
- Brand: {brand_name}
- Creative type: {creative_type}
- Main headline: {main_headline}
- Subheadline: {subheadline}
- Supporting content: {body_text}
- Key points: {key_points}
- Call to action: {call_to_action}
- Brand colors: {brand_colors}
- Visual style: {visual_style}
- Visual concept: {visual_concept}
- Target audience: {target_audience}
- Publishing platform: {platform}
- Canvas width: {image_width} px
- Canvas height: {image_height} px
- Logo reference: {logo_reference}
- Design reference: {reference_image}
- Text accuracy requirements: {exact_text}
- Negative instructions: {negative_instructions}

## DESIGN INSTRUCTIONS

1. Analyze the input and develop a visual concept appropriate for the creative type and target audience.

2. Create a premium, publication-ready design with strong visual storytelling, deliberate composition, professional typography, and consistent brand identity.

3. Make the main headline the primary focal point. Organize the supporting text, key points, and CTA using a clear visual hierarchy.

4. Use the requested visual concept to create meaningful, high-quality imagery. Avoid generic diagrams and unrelated decorative elements.

5. Apply the specified brand colors with sophisticated contrast, lighting, and depth. Do not force gradients or 3D effects when they do not suit the content.

6. Preserve the provided logo and reference image characteristics where appropriate. Do not invent logos or company information.

7. Render every supplied text element accurately. Do not invent, omit, duplicate, or rewrite required wording.

8. Optimize the composition for the specified platform and exact canvas dimensions. Keep important elements inside safe margins and ensure readability at feed size.

9. Follow all negative instructions. Never produce a dashboard, wireframe, generic presentation slide, or unfinished mockup unless specifically requested.

10. If exact typography cannot be guaranteed by the image model, generate the artwork with reserved text areas and add the final text programmatically or in a design editor.

## FINAL VALIDATION
Check brand consistency, spelling, readability, visual hierarchy, composition, dimensions, and the presence of every required content element.

## OUTPUT
Generate the finished creative, not merely a description of it. The result should look professionally art-directed, distinctive, polished, and ready to publish.""",
    input_variables=[
        "brand_name",
        "creative_type",
        "main_headline",
        "subheadline",
        "body_text",
        "key_points",
        "call_to_action",
        "brand_colors",
        "visual_style",
        "visual_concept",
        "target_audience",
        "platform",
        "image_width",
        "image_height",
        "logo_reference",
        "reference_image",
        "exact_text",
        "negative_instructions",
    ],
)

s = StrOutputParser()

def get_chain(model_name: str = DEFAULT_MODEL, custom_api_key: str = None):
    active_key = (custom_api_key or api_key).strip()
    llm = ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=active_key if active_key else None
    )
    return p1 | llm | s

# Export default model and chain for backwards compatibility
try:
    model = ChatGoogleGenerativeAI(
        model=DEFAULT_MODEL,
        google_api_key=api_key if api_key else None
    )
    chain = p1 | model | s
except Exception:
    model = None
    chain = None

import io
import re
from PIL import Image, ImageDraw, ImageFont, ImageColor

def parse_brand_palette(brand_colors: str):
    """Parses color names, hex codes, or descriptions into rich, harmonious RGB tuples."""
    text = (brand_colors or "").strip().lower()

    # 1. Preset modern design palettes for named colors
    if any(k in text for k in ["green", "emerald", "mint", "lime", "forest", "olive"]):
        return {
            "primary": (16, 185, 129),    # Emerald 500
            "accent": (52, 211, 153),     # Emerald 400
            "subtle": (167, 243, 208),    # Emerald 200
            "glow1": (5, 150, 105),       # Deep Emerald
            "glow2": (34, 197, 94),       # Vibrant Green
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

    # 2. Extract hex color if present (e.g. #10B981)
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

    # 3. Try generic PIL getrgb for other color words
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

    # 4. Default: Classic LinkedIn Electric Cobalt Blue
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
    # Ensure reasonable bounded resolution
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

    # 1. Subtle Background Gradients & Glows themed with brand colors
    # Top-left accent glow
    for r in range(260, 0, -10):
        alpha = int(16 * (1 - r / 260))
        draw.ellipse(
            (-60 - r, -60 - r, 300 + r, 300 + r),
            fill=(*p_glow1, alpha),
        )
    # Bottom-right accent glow
    for r in range(320, 0, -12):
        alpha = int(20 * (1 - r / 320))
        draw.ellipse(
            (w - 200 - r, h - 200 - r, w + 120 + r, h + 120 + r),
            fill=(*p_glow2, alpha),
        )

    # 2. Outer Glassmorphic Border
    margin = int(min(w, h) * 0.05)
    draw.rounded_rectangle(
        (margin, margin, w - margin, h - margin),
        radius=int(min(w, h) * 0.025),
        outline=(255, 255, 255, 35),
        width=2,
    )

    # 3. Inner Card Panel
    card_margin = margin + int(min(w, h) * 0.04)
    draw.rounded_rectangle(
        (card_margin, card_margin, w - card_margin, h - card_margin),
        radius=int(min(w, h) * 0.02),
        fill=(15, 23, 42, 190),
        outline=(*p_primary, 90),
        width=2,
    )

    # Content Padding inside Card
    cx = card_margin + int(min(w, h) * 0.05)
    cy = card_margin + int(min(w, h) * 0.05)
    max_text_w = (w - card_margin) - cx - int(min(w, h) * 0.05)

    # Fonts fallback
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

    # A. Header (Brand Badge & Category Tag)
    brand_title = (brand_name or "BRAND").upper()
    draw.text((cx, cy), brand_title, fill=(*p_accent, 255), font=font_brand)

    # Category Badge on Right
    badge_text = "LINKEDIN INSIGHT"
    draw.text((w - card_margin - int(min(w, h) * 0.26), cy + 2), badge_text, fill=(148, 163, 184, 230), font=font_badge)

    cy += int(min(w, h) * 0.065)

    # Decorative Rule themed to primary brand accent
    draw.line((cx, cy, cx + int(w * 0.18), cy), fill=(*p_primary, 255), width=3)
    cy += int(min(w, h) * 0.035)

    # Helper text wrapper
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

    # B. Main Headline (Bold, prominent)
    if headline:
        head_lines = wrap_text(headline, font_title, max_text_w)[:4]
        for line in head_lines:
            draw.text((cx, cy), line, fill=(255, 255, 255, 255), font=font_title)
            bbox = draw.textbbox((cx, cy), line, font=font_title)
            cy += (bbox[3] - bbox[1]) + int(min(w, h) * 0.015)
        cy += int(min(w, h) * 0.02)

    # C. Subheadline themed to subtle brand tint
    if subheadline and subheadline != "N/A":
        sub_lines = wrap_text(subheadline, font_sub, max_text_w)[:3]
        for line in sub_lines:
            draw.text((cx, cy), line, fill=(*p_subtle, 240), font=font_sub)
            bbox = draw.textbbox((cx, cy), line, font=font_sub)
            cy += (bbox[3] - bbox[1]) + int(min(w, h) * 0.012)
        cy += int(min(w, h) * 0.025)

    # D. Key Points / Highlights Box
    if key_points and key_points != "N/A":
        points = [p.strip().lstrip("•-* ") for p in key_points.split("\n") if p.strip()][:4]
        if points:
            box_h = len(points) * int(min(w, h) * 0.046) + int(min(w, h) * 0.03)
            # Accent container with brand color border
            draw.rounded_rectangle(
                (cx, cy, cx + max_text_w, cy + box_h),
                radius=10,
                fill=(11, 19, 38, 220),
                outline=(*p_accent, 60),
                width=1,
            )
            py = cy + int(min(w, h) * 0.018)
            for p in points:
                # Bullet dot themed to brand accent
                draw.ellipse(
                    (cx + int(min(w, h) * 0.02), py + int(min(w, h) * 0.007), cx + int(min(w, h) * 0.028), py + int(min(w, h) * 0.015)),
                    fill=(*p_accent, 255),
                )
                wrapped_p = wrap_text(p, font_bullet, max_text_w - int(min(w, h) * 0.06))[:1]
                p_text = wrapped_p[0] if wrapped_p else p
                draw.text((cx + int(min(w, h) * 0.04), py), p_text, fill=(241, 245, 249, 245), font=font_bullet)
                py += int(min(w, h) * 0.044)
            cy += box_h + int(min(w, h) * 0.03)

    # E. Supporting Narrative / Body text
    if body_text and body_text != "N/A":
        body_lines = wrap_text(body_text, font_body, max_text_w)[:3]
        for line in body_lines:
            draw.text((cx, cy), line, fill=(148, 163, 184, 220), font=font_body)
            bbox = draw.textbbox((cx, cy), line, font=font_body)
            cy += (bbox[3] - bbox[1]) + int(min(w, h) * 0.01)
        cy += int(min(w, h) * 0.02)

    # F. Bottom CTA Button themed to primary brand color
    btn_y = h - card_margin - int(min(w, h) * 0.1)
    btn_h = int(min(w, h) * 0.065)
    cta_label = cta if cta and cta != "N/A" else "Read More & Connect →"
    
    # Smart width calculation so text does not clip
    c_bbox = draw.textbbox((0, 0), cta_label, font=font_cta)
    txt_w = c_bbox[2] - c_bbox[0]
    txt_h = c_bbox[3] - c_bbox[1]
    btn_w = max(int(max_text_w * 0.45), min(max_text_w, txt_w + int(min(w, h) * 0.08)))
    
    if txt_w > (btn_w - int(min(w, h) * 0.04)) and len(cta_label) > 46:
        cta_label = cta_label[:44] + "…"
        c_bbox = draw.textbbox((0, 0), cta_label, font=font_cta)
        txt_w = c_bbox[2] - c_bbox[0]
        txt_h = c_bbox[3] - c_bbox[1]

    draw.rounded_rectangle(
        (cx, btn_y, cx + btn_w, btn_y + btn_h),
        radius=int(btn_h * 0.3),
        fill=(*p_primary, 255),
    )
    draw.text(
        (cx + (btn_w - txt_w) // 2, btn_y + (btn_h - txt_h) // 2 - 2),
        cta_label,
        fill=(255, 255, 255, 255),
        font=font_cta,
    )

    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG", quality=95)
    buf.seek(0)
    return buf

# ==============================================================================
# STREAMLIT FRONTEND APPLICATION
# ==============================================================================
st.set_page_config(
    page_title="LinkedIn Creative Studio Pro",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom LinkedIn Electric Cobalt & Deep Midnight Glassmorphism Theme
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Outfit:wght@500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap');

    /* Global Dark Obsidian/Navy Theme */
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        background-color: #030712 !important;
        background-image: 
            radial-gradient(at 0% 0%, rgba(10, 102, 194, 0.18) 0px, transparent 50%),
            radial-gradient(at 100% 10%, rgba(56, 189, 248, 0.12) 0px, transparent 45%),
            radial-gradient(at 50% 100%, rgba(99, 102, 241, 0.08) 0px, transparent 55%),
            radial-gradient(at 100% 90%, rgba(14, 165, 233, 0.09) 0px, transparent 40%);
        background-attachment: fixed;
        color: #F3F4F6;
    }

    /* Main Container Padding */
    .block-container {
        max-width: 1280px !important;
        padding-top: 1.8rem !important;
        padding-bottom: 4rem !important;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    /* Hero Banner Card */
    .hero-banner {
        position: relative;
        padding: 2.2rem 2.4rem;
        border-radius: 1.5rem;
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.85) 0%, rgba(10, 25, 47, 0.95) 50%, rgba(3, 7, 18, 0.9) 100%);
        border: 1px solid rgba(10, 102, 194, 0.35);
        box-shadow: 0 20px 45px -15px rgba(0, 0, 0, 0.7), 0 0 35px -5px rgba(10, 102, 194, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.12);
        backdrop-filter: blur(20px);
        margin-bottom: 2rem;
        overflow: hidden;
    }

    .hero-banner::after {
        content: '';
        position: absolute;
        top: -60%;
        right: -10%;
        width: 320px;
        height: 320px;
        background: radial-gradient(circle, rgba(10, 102, 194, 0.3) 0%, rgba(56, 189, 248, 0.1) 40%, transparent 70%);
        pointer-events: none;
        border-radius: 50%;
    }

    .hero-badge-wrap {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        margin-bottom: 0.85rem;
        flex-wrap: wrap;
    }

    .hero-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.32rem 0.85rem;
        border-radius: 9999px;
        background: linear-gradient(135deg, rgba(10, 102, 194, 0.25), rgba(56, 189, 248, 0.18));
        border: 1px solid rgba(56, 189, 248, 0.4);
        color: #38BDF8;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }

    .hero-title {
        font-family: 'Outfit', sans-serif;
        font-size: 2.6rem;
        font-weight: 800;
        line-height: 1.15;
        margin: 0 0 0.6rem 0;
        color: #FFFFFF;
        letter-spacing: -0.02em;
    }

    .linkedin-blue-text {
        background: linear-gradient(135deg, #0A66C2 0%, #38BDF8 50%, #60A5FA 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .hero-subtitle {
        color: #94A3B8;
        font-size: 1.05rem;
        line-height: 1.6;
        margin: 0;
        max-width: 800px;
    }

    /* Section Cards */
    .glass-card {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 1.1rem;
        padding: 1.5rem;
        backdrop-filter: blur(14px);
        margin-bottom: 1.25rem;
        box-shadow: 0 10px 25px -10px rgba(0, 0, 0, 0.5);
    }

    .card-title {
        font-family: 'Outfit', sans-serif;
        font-size: 1.15rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    /* Form Fields Styling */
    div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"] {
        background: rgba(11, 15, 23, 0.85) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 0.75rem !important;
        color: #F8FAFC !important;
        transition: all 0.2s ease-in-out !important;
    }

    div[data-baseweb="input"]:focus-within, div[data-baseweb="textarea"]:focus-within {
        border-color: #0A66C2 !important;
        box-shadow: 0 0 0 3px rgba(10, 102, 194, 0.3) !important;
    }

    div[data-baseweb="input"] input, div[data-baseweb="textarea"] textarea {
        color: #F8FAFC !important;
        font-size: 0.95rem !important;
    }

    label[data-testid="stWidgetLabel"] {
        color: #E2E8F0 !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        margin-bottom: 0.35rem !important;
    }

    /* Submit Button */
    div[data-testid="stFormSubmitButton"] > button {
        background: linear-gradient(135deg, #0A66C2 0%, #0284C7 50%, #0091FF 100%) !important;
        color: #FFFFFF !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 700 !important;
        font-size: 1.1rem !important;
        letter-spacing: 0.02em !important;
        border: none !important;
        border-radius: 0.85rem !important;
        padding: 0.85rem 1.8rem !important;
        box-shadow: 0 10px 25px -5px rgba(10, 102, 194, 0.5) !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
    }

    div[data-testid="stFormSubmitButton"] > button:hover {
        transform: translateY(-2px) scale(1.01) !important;
        box-shadow: 0 14px 32px -4px rgba(10, 102, 194, 0.7) !important;
        filter: brightness(1.1) !important;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #070B14 !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
    }

    .status-badge {
        background: rgba(15, 23, 42, 0.7);
        border: 1px solid rgba(10, 102, 194, 0.3);
        border-radius: 0.75rem;
        padding: 0.85rem 1rem;
        margin-top: 0.5rem;
        margin-bottom: 1.25rem;
    }

    .pulse-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #10B981;
        box-shadow: 0 0 8px #10B981;
        margin-right: 0.45rem;
    }

    /* Output Container */
    .output-card {
        background: rgba(15, 23, 42, 0.75);
        border: 1px solid rgba(10, 102, 194, 0.35);
        border-radius: 1.25rem;
        padding: 1.8rem;
        box-shadow: 0 15px 35px -10px rgba(0, 0, 0, 0.6);
        backdrop-filter: blur(16px);
        margin-top: 1.5rem;
    }

    .spec-pill {
        display: inline-block;
        background: rgba(30, 41, 59, 0.8);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 0.5rem;
        padding: 0.25rem 0.65rem;
        font-size: 0.8rem;
        color: #94A3B8;
        margin-right: 0.4rem;
        margin-bottom: 0.4rem;
    }
    
    .spec-pill strong {
        color: #F8FAFC;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Preset Templates for Quick Autofill
PRESETS = {
    "Custom Brief": {
        "brand_name": "",
        "creative_type": "Thought Leadership Carousel Cover",
        "main_headline": "",
        "subheadline": "",
        "body_text": "",
        "key_points": "",
        "call_to_action": "Follow for more insights | Link in comments",
        "brand_colors": "#0A66C2 (LinkedIn Blue), #0F172A (Deep Slate), #FFFFFF",
        "visual_style": "Minimalist High-Tech Corporate with subtle glowing glass gradients",
        "visual_concept": "Futuristic isometric visual representing automated intelligence",
        "target_audience": "B2B SaaS Founders, CTOs, and Product Leaders",
        "platform": "LinkedIn Feed (Portrait 1080x1350)",
        "width": 1080,
        "height": 1350,
        "logo_reference": "Minimal monochrome logo mark anchored top-right",
        "reference_image": "Sleek Apple Keynote / Stripe press release visual tone",
        "exact_text": "Retain headline and CTA with 100% typographic accuracy",
        "negative_instructions": "No cheesy stock handshakes, no low-res artifacts, no cluttered unaligned text, no cartoonish icons",
    },
    "🚀 B2B AI Thought Leadership": {
        "brand_name": "NexusAI Enterprise",
        "creative_type": "Executive Authority Carousel Slide",
        "main_headline": "The Silent Revolution: Why 82% of Manual SaaS Workflows Are Vanishing in 2026",
        "subheadline": "Autonomous agents aren't replacing teams — they're turning 3-person pods into 50-person output engines.",
        "body_text": "Across enterprise deployments, cognitive load is dropping by 60% while execution velocity triples. The competitive moat is no longer sheer headcount; it is orchestrating autonomous multi-agent pipelines.",
        "key_points": "• 10x faster execution cycle on complex triage\n• Zero human data re-entry friction\n• 99.4% deterministic accuracy with automated guardrails\n• Full SOC2 & GDPR privacy compliance",
        "call_to_action": "Read the Full 2026 Executive Benchmark Report → Link in comments",
        "brand_colors": "#0A66C2, #0284C7, #0B0F19, #38BDF8",
        "visual_style": "Premium Cyber-Executive Aesthetic, dark obsidian backdrop with crisp sapphire luminescence and glassmorphism",
        "visual_concept": "Glowing abstract neural data conduits intersecting an executive crystal prism, symbolizing clarity out of chaos",
        "target_audience": "VP of Engineering, Chief Technology Officers, Enterprise IT Architects",
        "platform": "LinkedIn Carousel (1080x1350 Portrait)",
        "width": 1080,
        "height": 1350,
        "logo_reference": "NexusAI geometric icon at top-left corner",
        "reference_image": "Linear.app style dark mode UI + Stripe annual report art direction",
        "exact_text": "Keep main headline and bullet statistics exact and prominently legible at mobile feed scale",
        "negative_instructions": "No generic robot graphics, no clip art, no stock photos of people in business suits pointing at laptops",
    },
    "💎 Product Launch & Feature Drop": {
        "brand_name": "Synthetix Cloud",
        "creative_type": "Flagship Product Feature Announcement",
        "main_headline": "Introducing CloudSync 3.0: Instant Zero-Lag Distributed State",
        "subheadline": "Real-time consistency across global edge regions in under 12 milliseconds.",
        "body_text": "Engineered from the ground up for mission-critical microservices. Zero downtime migrations, effortless rollback hooks, and native multi-cloud replication out of the box.",
        "key_points": "• Sub-12ms global edge propagation\n• 99.999% SLA availability guarantee\n• 1-line SDK integration for Python, Node & Go\n• Automatic cold-start mitigation",
        "call_to_action": "Try Free on AWS / GCP Today • Link in bio",
        "brand_colors": "#6366F1 (Electric Indigo), #0A66C2 (LinkedIn Blue), #10B981 (Emerald Accent), #030712",
        "visual_style": "Futuristic 3D Isometric Hardware/Cloud Architecture with subtle neon refraction and dark matte metal textures",
        "visual_concept": "A floating hyper-polished monolith server core surrounded by illuminated fiber rings emitting soft blue and violet photons",
        "target_audience": "DevOps Engineers, Cloud Architects, Technical Co-Founders",
        "platform": "LinkedIn Standard Post (1200x627 Landscape)",
        "width": 1200,
        "height": 627,
        "logo_reference": "Synthetix Cloud emblem in upper right",
        "reference_image": "Vercel / Supabase launch week promotional visuals",
        "exact_text": "All feature bullet points must match exact wording",
        "negative_instructions": "No blurry text, no cluttered layout, no overly dense diagrams, no outdated server rack photography",
    },
    "👥 Executive Hiring & Culture Spotlight": {
        "brand_name": "Aura Labs",
        "creative_type": "Strategic Leadership Hiring Banner",
        "main_headline": "We're Hiring: Principal AI Research Scientists & Staff Systems Architects",
        "subheadline": "Join our founding research team pushing the boundaries of multimodal intelligence in San Francisco & Remote.",
        "body_text": "We are a high-density team of engineers and scientists backed by top tier tier-1 funds. If you obsess over low-latency inference, model safety, and autonomous systems, your highest-impact work starts here.",
        "key_points": "• Top 1% competitive equity & compensation\n• Unlimited compute cluster access (H100/H200 tier)\n• Fully remote-friendly or SF HQ\n• Comprehensive health, wellness & annual offsite stipend",
        "call_to_action": "Explore Open Roles & Apply directly: auralabs.ai/careers",
        "brand_colors": "#0A66C2, #38BDF8, #F8FAFC, #0F172A",
        "visual_style": "Clean Editorial Typography, warm cinematic executive lighting, high contrast and sophisticated minimalist layout",
        "visual_concept": "Minimalist architectural glass space overlooking a luminous horizon, symbolizing pioneering vision and deep focus",
        "target_audience": "Staff/Principal Engineers, Senior Researchers, Tech Leads",
        "platform": "LinkedIn Square (1080x1080)",
        "width": 1080,
        "height": 1080,
        "logo_reference": "Aura Labs minimalist wordmark centered at top",
        "reference_image": "OpenAI / Anthropic recruitment campaign aesthetics",
        "exact_text": "Exact title 'Principal AI Research Scientists & Staff Systems Architects' must be verbatim",
        "negative_instructions": "No generic cheesy office photos, no clipart 'we are hiring' stamps, no megaphone illustrations",
    },
}

# Sidebar Controls
with st.sidebar:
    st.markdown("### 💼 Studio Controls")
    
    st.markdown(
        f"""
        <div class="status-badge">
            <div style="font-size: 0.76rem; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.3rem;">ENGINE STATUS</div>
            <div style="font-weight: 600; font-size: 0.92rem; color: #F1F5F9; display: flex; align-items: center;">
                <span class="pulse-dot"></span> {'Connected' if api_key else 'API Key Required'}
            </div>
            <div style="font-size: 0.78rem; color: #64748B; margin-top: 0.35rem;">
                Key: <code>{api_key[:6]}...{api_key[-4:] if len(api_key) > 10 else ''}</code>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    selected_model = st.selectbox(
        "🧠 Generative Model",
        options=FALLBACK_MODELS,
        index=0,
        help="Model used to direct and generate the LinkedIn creative brief and composition.",
    )

    custom_key_input = st.text_input(
        "🔑 Custom Google API Key (Optional)",
        value="",
        type="password",
        placeholder="Override default .env key",
        help="Leave empty to use key from .env file.",
    )

    st.divider()

    st.markdown("#### ⚡ Quick Preset Loader")
    preset_choice = st.selectbox(
        "Load Pre-Configured Campaign:",
        options=list(PRESETS.keys()),
        index=1,
    )

    selected_preset = PRESETS[preset_choice]

    st.caption("Selecting a preset automatically populates industry-standard copy and art direction parameters.")

    st.divider()
    st.markdown("#### 📐 Platform Dimension Presets")
    dimension_mode = st.selectbox(
        "Format & Aspect Ratio:",
        [
            "LinkedIn Portrait / Carousel (1080 x 1350)",
            "LinkedIn Feed Landscape (1200 x 627)",
            "LinkedIn Feed Square (1080 x 1080)",
            "LinkedIn Company Banner (1584 x 396)",
            "Custom Dimensions",
        ],
        index=0,
    )

    if dimension_mode == "LinkedIn Portrait / Carousel (1080 x 1350)":
        preset_w, preset_h = 1080, 1350
    elif dimension_mode == "LinkedIn Feed Landscape (1200 x 627)":
        preset_w, preset_h = 1200, 627
    elif dimension_mode == "LinkedIn Feed Square (1080 x 1080)":
        preset_w, preset_h = 1080, 1080
    elif dimension_mode == "LinkedIn Company Banner (1584 x 396)":
        preset_w, preset_h = 1584, 396
    else:
        preset_w, preset_h = selected_preset.get("width", 1080), selected_preset.get("height", 1350)


# Hero Header Section
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-badge-wrap">
            <span class="hero-badge">⚡ AI Creative Director</span>
            <span class="hero-badge" style="background: rgba(16, 185, 129, 0.15); border-color: rgba(16, 185, 129, 0.3); color: #34D399;">Ready for LinkedIn Feed</span>
        </div>
        <h1 class="hero-title">LinkedIn <span class="linkedin-blue-text">Creative Studio</span> Pro</h1>
        <p class="hero-subtitle">
            Art-direct publication-grade corporate creatives, viral thought leadership slides, and high-converting enterprise campaigns with Gemini.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Tabs for Structured Creative Configuration
tab_form, tab_preview = st.tabs(["🎨 Creative Director Studio", "👁️ Prompt Blueprint & Reference"])

with tab_form:
    with st.form("linkedin_creative_form"):
        col_left, col_right = st.columns([1, 1], gap="medium")

        with col_left:
            st.markdown("#### 🏢 Brand Strategy & Copywriting")
            
            f_brand_name = st.text_input(
                "Brand / Company Name",
                value=selected_preset.get("brand_name", "NexusAI"),
                placeholder="e.g. Acme Cloud, Personal Brand, TechCorp",
            )

            f_creative_type = st.selectbox(
                "Creative Type",
                options=[
                    "Thought Leadership Carousel Slide",
                    "Flagship Product Feature Announcement",
                    "Strategic Leadership Hiring Banner",
                    "Client Case Study / Social Proof Infographic",
                    "Executive Quote & Authority Card",
                    "Industry Benchmark / Data Chart Graphic",
                ],
                index=0 if "Carousel" in selected_preset.get("creative_type", "") else (
                    1 if "Feature" in selected_preset.get("creative_type", "") else (
                        2 if "Hiring" in selected_preset.get("creative_type", "") else 0
                    )
                ),
            )

            f_main_headline = st.text_input(
                "Main Focal Headline (Required)",
                value=selected_preset.get("main_headline", ""),
                placeholder="e.g. The Future of AI in Enterprise Workflows",
                help="This is the primary visual hook of the graphic.",
            )

            f_subheadline = st.text_area(
                "Subheadline / Context Hook",
                value=selected_preset.get("subheadline", ""),
                placeholder="e.g. Why 90% of legacy workflows will be autonomous by next quarter",
                height=70,
            )

            f_body_text = st.text_area(
                "Supporting Narrative / Body Text",
                value=selected_preset.get("body_text", ""),
                placeholder="Deep dive explanation, context or value proposition paragraph",
                height=100,
            )

            f_key_points = st.text_area(
                "Key Points / Bullet Points (One per line)",
                value=selected_preset.get("key_points", ""),
                placeholder="• Point 1: 10x ROI\n• Point 2: Zero code setup\n• Point 3: SOC2 Compliant",
                height=120,
            )

            f_call_to_action = st.text_input(
                "Call To Action (CTA)",
                value=selected_preset.get("call_to_action", "Read the report → Link in comments"),
                placeholder="e.g. Download the Whitepaper | Link in comments",
            )

            f_target_audience = st.text_input(
                "Target Audience Profile",
                value=selected_preset.get("target_audience", "B2B SaaS Executives & Decision Makers"),
                placeholder="e.g. VPs of Sales, Seed Founders, Machine Learning Engineers",
            )

        with col_right:
            st.markdown("#### 🎨 Visual Art Direction & Canvas")

            f_visual_concept = st.text_area(
                "Visual Concept & Core Imagery",
                value=selected_preset.get("visual_concept", ""),
                placeholder="Describe what visual metaphor or subject should dominate the artwork",
                height=100,
            )

            f_visual_style = st.text_input(
                "Visual Art Style & Lighting",
                value=selected_preset.get("visual_style", "Minimalist High-Tech Corporate with subtle glowing glass gradients"),
                placeholder="e.g. Clean Bauhaus, Cyber Glassmorphism, Matte Dark Mode, Editorial 3D",
            )

            f_brand_colors = st.text_input(
                "Brand Color Palette",
                value=selected_preset.get("brand_colors", "#0A66C2 (LinkedIn Blue), #0F172A (Deep Slate), #FFFFFF"),
                placeholder="e.g. #0A66C2, #000000, #38BDF8, #F3F4F6",
            )

            col_dim1, col_dim2 = st.columns(2)
            with col_dim1:
                f_width = st.number_input(
                    "Canvas Width (px)",
                    min_value=300,
                    max_value=3840,
                    value=preset_w,
                    step=10,
                )
            with col_dim2:
                f_height = st.number_input(
                    "Canvas Height (px)",
                    min_value=300,
                    max_value=3840,
                    value=preset_h,
                    step=10,
                )

            f_platform = st.text_input(
                "Publishing Platform & Placement",
                value="LinkedIn Feed",
            )

            f_logo_ref = st.text_input(
                "Logo Reference & Placement Rule",
                value=selected_preset.get("logo_reference", "Monochrome brand logo badge anchored top-right"),
                placeholder="e.g. Top-right watermark, minimalist white emblem",
            )

            f_reference_image = st.text_input(
                "Design Style Benchmark / Reference",
                value=selected_preset.get("reference_image", "Apple Keynote + Stripe landing page visual polish"),
                placeholder="e.g. Stripe Press Release, Linear.app Dark Theme, Figma Launch Banner",
            )

            f_exact_text = st.text_input(
                "Exact Typography Requirement",
                value=selected_preset.get("exact_text", "Headline and numbers must be rendered 100% verbatim"),
            )

            f_negative_instructions = st.text_area(
                "Negative Prompts & Disallowed Elements",
                value=selected_preset.get("negative_instructions", "No cheesy stock handshakes, no low resolution, no blurry fonts, no generic cliparts"),
                height=70,
            )

        st.markdown("<br>", unsafe_allow_html=True)
        submitted = st.form_submit_button(
            "⚡ Generate Art-Directed LinkedIn Creative",
            use_container_width=True,
        )

with tab_preview:
    st.markdown("### 📋 Live Art Direction Prompt Blueprint")
    st.caption("Here is how the system translates your form variables into the exact prompt sent to Gemini:")
    
    preview_data = {
        "brand_name": f_brand_name if 'f_brand_name' in locals() else selected_preset.get("brand_name", "NexusAI"),
        "creative_type": f_creative_type if 'f_creative_type' in locals() else selected_preset.get("creative_type", "Thought Leadership"),
        "main_headline": f_main_headline if 'f_main_headline' in locals() else selected_preset.get("main_headline", "Main Headline"),
        "subheadline": f_subheadline if 'f_subheadline' in locals() else selected_preset.get("subheadline", ""),
        "body_text": f_body_text if 'f_body_text' in locals() else selected_preset.get("body_text", ""),
        "key_points": f_key_points if 'f_key_points' in locals() else selected_preset.get("key_points", ""),
        "call_to_action": f_call_to_action if 'f_call_to_action' in locals() else selected_preset.get("call_to_action", ""),
        "brand_colors": f_brand_colors if 'f_brand_colors' in locals() else selected_preset.get("brand_colors", ""),
        "visual_style": f_visual_style if 'f_visual_style' in locals() else selected_preset.get("visual_style", ""),
        "visual_concept": f_visual_concept if 'f_visual_concept' in locals() else selected_preset.get("visual_concept", ""),
        "target_audience": f_target_audience if 'f_target_audience' in locals() else selected_preset.get("target_audience", ""),
        "platform": f_platform if 'f_platform' in locals() else "LinkedIn",
        "image_width": f_width if 'f_width' in locals() else preset_w,
        "image_height": f_height if 'f_height' in locals() else preset_h,
        "logo_reference": f_logo_ref if 'f_logo_ref' in locals() else selected_preset.get("logo_reference", ""),
        "reference_image": f_reference_image if 'f_reference_image' in locals() else selected_preset.get("reference_image", ""),
        "exact_text": f_exact_text if 'f_exact_text' in locals() else selected_preset.get("exact_text", ""),
        "negative_instructions": f_negative_instructions if 'f_negative_instructions' in locals() else selected_preset.get("negative_instructions", ""),
    }

    st.code(p1.format(**preview_data), language="markdown")

# Execution Handler
if submitted:
    if not f_main_headline.strip():
        st.warning("⚠️ Please provide at least a Main Headline to guide the creative direction.")
    else:
        st.markdown(
            """
            <div class="output-card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                    <div style="font-family: 'Outfit', sans-serif; font-size: 1.3rem; font-weight: 700; color: #FFFFFF;">
                        🎨 Generated Creative Brief & Art Direction
                    </div>
                    <div>
                        <span class="spec-pill">Canvas: <strong>""" + str(f_width) + "x" + str(f_height) + """px</strong></span>
                        <span class="spec-pill">Format: <strong>""" + str(f_platform) + """</strong></span>
                    </div>
                </div>
            """,
            unsafe_allow_html=True,
        )

        input_payload = {
            "brand_name": f_brand_name.strip() or "Brand",
            "creative_type": f_creative_type,
            "main_headline": f_main_headline.strip(),
            "subheadline": f_subheadline.strip() or "N/A",
            "body_text": f_body_text.strip() or "N/A",
            "key_points": f_key_points.strip() or "N/A",
            "call_to_action": f_call_to_action.strip() or "N/A",
            "brand_colors": f_brand_colors.strip() or "Corporate Navy & White",
            "visual_style": f_visual_style.strip() or "Professional Minimalist",
            "visual_concept": f_visual_concept.strip() or "Clean executive visual composition",
            "target_audience": f_target_audience.strip() or "LinkedIn Professionals",
            "platform": f_platform.strip() or "LinkedIn",
            "image_width": str(f_width),
            "image_height": str(f_height),
            "logo_reference": f_logo_ref.strip() or "Top corner badge",
            "reference_image": f_reference_image.strip() or "Modern corporate typography",
            "exact_text": f_exact_text.strip() or "Verbatim headline",
            "negative_instructions": f_negative_instructions.strip() or "No low quality elements",
        }

        try:
            # Generate & Display the Finished Graphic Canvas
            st.markdown("### 🖼️ Finished Publication-Ready Creative Canvas")
            try:
                creative_img_bytes = render_linkedin_creative(
                    headline=f_main_headline.strip(),
                    subheadline=f_subheadline.strip(),
                    body_text=f_body_text.strip(),
                    key_points=f_key_points.strip(),
                    brand_name=f_brand_name.strip(),
                    cta=f_call_to_action.strip(),
                    brand_colors=f_brand_colors.strip(),
                    width=f_width,
                    height=f_height,
                    visual_style=f_visual_style.strip(),
                )
                col_img, col_info = st.columns([1.2, 0.8], gap="large")
                with col_img:
                    st.image(creative_img_bytes, caption=f"LinkedIn {f_platform} ({f_width}x{f_height})", use_container_width=True)
                    st.download_button(
                        label="⬇️ Download LinkedIn Graphic (PNG)",
                        data=creative_img_bytes.getvalue(),
                        file_name=f"linkedin_creative_{f_width}x{f_height}.png",
                        mime="image/png",
                        type="primary",
                        use_container_width=True,
                    )
                with col_info:
                    st.markdown(
                        f"""
                        <div style="background: rgba(15, 23, 42, 0.6); padding: 1.2rem; border-radius: 0.85rem; border: 1px solid rgba(10, 102, 194, 0.25);">
                            <h4 style="margin: 0 0 0.6rem 0; color: #38BDF8; font-size: 1rem;">📐 Asset Specifications</h4>
                            <ul style="color: #CBD5E1; font-size: 0.88rem; line-height: 1.7; padding-left: 1.2rem; margin: 0;">
                                <li><strong>Dimensions:</strong> {f_width} x {f_height} px</li>
                                <li><strong>Format:</strong> High-Res PNG (Feed Ready)</li>
                                <li><strong>Visual Tone:</strong> {f_visual_style}</li>
                                <li><strong>Brand Accent:</strong> {f_brand_colors}</li>
                            </ul>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                st.success("✅ Creative Graphic Generated! You can download your asset above.")
            except Exception as img_err:
                st.error(f"⚠️ Could not build creative canvas: {str(img_err)}")
        except Exception as e:
            st.error(f"⚠️ Error: {str(e)}")

        st.markdown("</div>", unsafe_allow_html=True)
