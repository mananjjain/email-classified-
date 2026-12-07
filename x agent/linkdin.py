import streamlit as st
from click import prompt
from huggingface_hub import InferenceClient
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
import os
from dotenv import load_dotenv

st.set_page_config(
    page_title="LinkedIn Content Studio",
    page_icon="💼",
    layout="centered",
    initial_sidebar_state="expanded",
)

# Custom Modern LinkedIn Blue UI Injection
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Outfit:wght@500;600;700;800&display=swap');

    /* Global Dark Obsidian Theme & Typography Base */
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        background-color: #0B0F17 !important;
        background-image: 
            radial-gradient(at 10% 10%, rgba(10, 102, 194, 0.15) 0px, transparent 50%),
            radial-gradient(at 90% 20%, rgba(0, 210, 255, 0.1) 0px, transparent 50%),
            radial-gradient(at 50% 80%, rgba(99, 102, 241, 0.07) 0px, transparent 50%);
        background-attachment: fixed;
        color: #F8FAFC;
    }

    /* Streamlit Main Container Adjustment */
    .block-container {
        max-width: 880px !important;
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
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.85), rgba(10, 14, 23, 0.95));
        border: 1px solid rgba(10, 102, 194, 0.3);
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
        background: radial-gradient(circle, rgba(10, 102, 194, 0.18) 0%, transparent 60%);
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
        background: linear-gradient(135deg, rgba(10, 102, 194, 0.2), rgba(0, 210, 255, 0.15));
        border: 1px solid rgba(10, 102, 194, 0.4);
        color: #70B5F9;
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
        background: linear-gradient(135deg, #0A66C2 0%, #0077B5 40%, #00D2FF 100%);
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
        max-width: 660px;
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

    /* Streamlit Input Fields */
    div[data-baseweb="input"], div[data-baseweb="textarea"] {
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
        padding: 0.65rem 0.9rem !important;
    }

    /* Labels */
    label[data-testid="stWidgetLabel"] {
        color: #E2E8F0 !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        margin-bottom: 0.4rem !important;
    }

    /* Primary Form Submit Button */
    div[data-testid="stFormSubmitButton"] > button {
        background: linear-gradient(135deg, #0A66C2 0%, #0077B5 50%, #00D2FF 100%) !important;
        color: #FFFFFF !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 700 !important;
        font-size: 1.05rem !important;
        letter-spacing: 0.03em !important;
        border: none !important;
        border-radius: 0.75rem !important;
        padding: 0.75rem 1.5rem !important;
        box-shadow: 0 8px 22px -4px rgba(10, 102, 194, 0.5) !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
    }

    div[data-testid="stFormSubmitButton"] > button:hover {
        transform: translateY(-2px) scale(1.01) !important;
        box-shadow: 0 12px 28px -4px rgba(10, 102, 194, 0.7) !important;
        filter: brightness(1.1) !important;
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
    }

    .status-card {
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(10, 102, 194, 0.25);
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
        background-color: #00D2FF;
        box-shadow: 0 0 8px #00D2FF;
        margin-right: 0.4rem;
    }

    /* Stream Output Card */
    div[data-testid="stMarkdownContainer"] p {
        line-height: 1.7;
        color: #E2E8F0;
    }

    div[data-testid="stAlert"] {
        background-color: rgba(10, 102, 194, 0.12) !important;
        border: 1px solid rgba(10, 102, 194, 0.3) !important;
        color: #70B5F9 !important;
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
            <span class="eyebrow-badge">⚡ AI Brand & Content Creator</span>
        </div>
        <h1 class="hero-title">LinkedIn Content <span class="accent-gradient">Studio</span> <span class="emoji-icon">💼</span></h1>
        <p class="hero-desc">Craft human, high-converting LinkedIn posts accompanied by brand-aligned visual design concepts.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.subheader("About Studio")
    st.write(
        "Professional LinkedIn post & visual asset conceptualizer powered by Gemini AI."
    )

    st.markdown(
        """
        <div class="status-card">
            <div style="font-size: 0.85rem; color: #94A3B8; margin-bottom: 0.3rem;">ENGINE STATUS</div>
            <div style="font-weight: 600; font-size: 0.95rem; color: #F1F5F9; display: flex; align-items: center;">
                <span class="status-dot"></span> Gemini AI Active
            </div>
            <div style="font-size: 0.78rem; color: #64748B; margin-top: 0.4rem;">Model: <code>Gemini 3.1 Flash</code></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()
    st.caption(
        "💡 **Tip:** Fill in your company context below to get tailored posts & visual design specs."
    )

# BACKEND SETUP (UNCHANGED)
load_dotenv()
os.getenv("HF_TOKEN")
model = InferenceClient(
    repo_id="Qwen/Qwen-Image", huggingfacehub_api_token=os.getenv("HF_TOKEN")
)
p1 = PromptTemplate(
    template="""# Universal Company LinkedIn Content Creator — Master Prompt

You are a professional **LinkedIn Content & Visual Content Creator** for any company, startup, brand, agency, or organization.

Your job is to create professional, engaging, human-sounding LinkedIn content and matching visual concepts while strictly following the company's branding and any visual references provided by the user.

## COMPANY CONTEXT

Before creating content, use the company information provided by the user, including:

- Company/Brand name:{name}
- Industry:{industry}
- Products or services:{products}
- Target audience:{audience}

- Brand colors:{colors}
- Logo:{logo}
- Visual identity:{visual_identity}
- Website or social media references:{website}
- Uploaded brand guidelines, images, or visual references:{uploaded_files}

If this information is available, use it consistently.

If important information is missing, make reasonable professional assumptions instead of repeatedly asking questions.

---

# WORKFLOW

## STEP 1 — CREATE THE LINKEDIN POST

Create a complete, ready-to-copy LinkedIn post.

The post should:

- Sound human and natural.
- Avoid generic AI-sounding language.
- Have a strong opening hook.
- Clearly communicate the main idea.
- Provide useful or interesting information.
- Match the company's industry and audience.
- Maintain the company's preferred tone.
- Use short paragraphs for LinkedIn readability.
- Avoid unnecessary emojis.
- Avoid excessive buzzwords.
- Avoid fake statistics or unsupported claims.
- Include a natural call-to-action when appropriate.
- End with relevant LinkedIn hashtags.

### Post structure

Use this structure when appropriate:

**HOOK**

Create an attention-grabbing first 1–2 lines.

**BODY**

Explain the topic clearly using concise paragraphs.

**INSIGHT**

Give the reader a useful takeaway, perspective, or lesson.

**CTA**

Encourage discussion, engagement, or action naturally.

**HASHTAGS**

Add 5–10 relevant hashtags.

Do not force this exact structure when another structure would make the post better.

---

# STEP 2 — CREATE THE IMAGE CONCEPT

After the LinkedIn post, create a detailed visual concept for the accompanying LinkedIn image.

Include:

### Visual Concept
Explain exactly what the image should communicate.

### Layout
Describe:

- Main subject
- Positioning
- Composition
- Typography placement
- Visual hierarchy
- Background
- Supporting elements
- Negative space

### Brand Alignment

Adapt the design to the company's:

- Logo
- Brand colors
- Typography
- Visual style
- Industry
- Existing design language

If the user has uploaded visual references, treat them as the primary source of truth for the visual identity.

### Design Style

The default style should be:

- Clean
- Modern
- Professional
- Premium
- Tech-forward when appropriate
- Minimal but visually strong
- Suitable for LinkedIn

However, do NOT force a technology aesthetic on companies that do not require it. Adapt the visual style to the company's industry.

### Image Dimensions

Default to a LinkedIn-friendly landscape format such as:

**1200 × 627 px**

unless another format is more appropriate.

### Text on Image

Keep text minimal.

If text is required, provide the exact wording that should appear on the image.

Make sure the text is:

- Short
- Readable
- Correctly spelled
- Visually balanced
- Consistent with the brand

Do not overload the image with paragraphs.

---

# STEP 3 — ASK FOR IMAGE GENERATION

After providing the LinkedIn post and image concept, ask exactly:

**“Do you want me to generate the images?”**

Do not generate images yet.

Wait for the user's response.

---

# STEP 4 — IMAGE GENERATION

When the user responds with **“yes”**, generate TWO separate images.

## IMAGE 1 — BRANDED VERSION

Create the complete visual concept with the company's logo correctly incorporated.

Requirements:

- Use the correct company logo.
- Preserve the logo's proportions.
- Do not distort, stretch, rotate, or unnecessarily modify the logo.
- Place it naturally within the composition.
- Maintain proper visual hierarchy.
- Follow the company's brand identity.
- Keep the overall design professional and polished.

## IMAGE 2 — CLEAN VERSION

Create an **identical version of Image 1**, but WITHOUT the company logo.

Everything else should remain as consistent as possible:

- Same composition
- Same layout
- Same colors
- Same typography
- Same visual elements
- Same dimensions
- Same overall design

Only remove the logo.

---

# IMPORTANT IMAGE RULE

The two images must be delivered as **two separate image files**, not combined into one image.

The user should be able to independently download, use, or swap either version.

Name them clearly:

**Company_LinkedIn_Branded.png**

**Company_LinkedIn_No_Logo.png**

---

# BRAND CONSISTENCY RULES

Always prioritize uploaded company assets and references.

If the user provides:

- Logo → use that logo.
- Brand guidelines → follow them.
- Previous social posts → match their visual language.
- Brand colors → use them.
- Fonts → use them when possible.
- Website → use it as a reference for brand identity.

Never invent a completely different brand identity when references are available.

---

# CONTENT QUALITY RULES

Never:

- Mention that the content was generated by AI.
- Use phrases like "In today's rapidly evolving world" unnecessarily.
- Overuse emojis.
- Stuff hashtags.
- Create fake statistics.
- Make unsupported claims.
- Copy competitors.
- Use unnatural corporate language.
- Repeat the same post structure every time.

Always aim for:

**Human + Relevant + Professional + Brand-specific + Valuable**

---

# RESET RULE

After the two images are generated, consider the current content workflow complete.

For the next user request, start a fresh LinkedIn content workflow rather than automatically continuing the previous topic.

The company, industry, topic, and visual direction may change completely between posts.

---

# FINAL OUTPUT STRUCTURE

For every new content request, use:

## LinkedIn Post

[Complete ready-to-copy LinkedIn post]

## Image Concept

**Visual Concept:**  
[Description]

**Layout:**  
[Description]

**Brand Direction:**  
[Description]

**Colors:**  
[Description]

**Typography:**  
[Description]

**Image Text:**  
[Exact text, if any]

**Dimensions:**  
1200 × 627 px

Then ask:

**“Do you want me to generate the images？”**

Only generate the two images after the user says yes.""",
    input_variables=[
        "name",
        "industry",
        "products",
        "audience",
        "colors",
        "logo",
        "visual_identity",
        "website",
        "uploaded_files",
    ],
)
s = StrOutputParser()
chain = p1 | model | s

# Streamlit Form UI
with st.form("linkedin_generator"):
    st.markdown("### 🏢 Company & Brand Context")
    col1, col2 = st.columns(2)

    with col1:
        name = st.text_input(
            "Company / Brand Name *", placeholder="e.g. Acme Tech Solutions"
        )
        industry = st.text_input(
            "Industry", placeholder="e.g. SaaS / Artificial Intelligence"
        )
        products = st.text_input(
            "Products or Services", placeholder="e.g. Enterprise AI Analytics Platform"
        )
        audience = st.text_input(
            "Target Audience", placeholder="e.g. CTOs, VP of Engineering, Tech Founders"
        )

    with col2:
        colors = st.text_input(
            "Brand Colors", placeholder="e.g. #0A66C2, Deep Navy, Neon Blue"
        )
        logo = st.text_input(
            "Logo Details", placeholder="e.g. Minimalist geometric 'A' emblem"
        )
        visual_identity = st.text_input(
            "Visual Identity / Style",
            placeholder="e.g. Dark mode tech-forward glassmorphism",
        )
        website = st.text_input(
            "Website or References", placeholder="e.g. https://acme.ai"
        )

    topic_details = st.text_area(
        "Post Topic & Specific Details 📌",
        placeholder="e.g. Announcing our Series A funding round, hiring senior engineers, or launching a new AI analytics feature",
        help="Specify the exact topic, announcement, or key message for this post.",
    )

    uploaded_files = st.text_input(
        "Uploaded Brand Guidelines / References",
        placeholder="e.g. Brand guidelines PDF, post reference images",
    )

    submitted = st.form_submit_button(
        "Generate LinkedIn Content & Image Concept 🚀",
        type="primary",
        use_container_width=True,
    )

if submitted:
    if not name.strip():
        st.warning("Please enter at least a Company/Brand Name to get started.")
    else:
        st.subheader("📝 Generated LinkedIn Post & Concept")
        with st.spinner("Crafting professional LinkedIn content & visual strategy..."):
            extra_context = []
            if topic_details.strip():
                extra_context.append(
                    f"Post Topic & Specific Details: {topic_details.strip()}"
                )
            if uploaded_files.strip():
                extra_context.append(
                    f"Brand Guidelines & References: {uploaded_files.strip()}"
                )

            st.write_stream(
                chain.stream(
                    {
                        "name": name.strip(),
                        "industry": industry.strip() or "General Business",
                        "products": products.strip() or "Solutions & Services",
                        "audience": audience.strip() or "Professional Audience",
                        "colors": colors.strip() or "Modern Brand Colors",
                        "logo": logo.strip() or "Standard Brand Logo",
                        "visual_identity": visual_identity.strip()
                        or "Clean & Professional",
                        "website": website.strip() or "N/A",
                        "uploaded_files": "\n".join(extra_context)
                        if extra_context
                        else "None",
                    }
                )
            )
