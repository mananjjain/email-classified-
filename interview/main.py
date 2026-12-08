from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
import os
from dotenv import load_dotenv
from langchain_classic.memory import ConversationBufferMemory
import streamlit as st

load_dotenv()
me=ConversationBufferMemory()
m = ChatOllama(model="qwen2.5:1.5b", temperature=0.7,memory=me)

p1 = PromptTemplate(
    template="""# MASTER PROMPT – AI INTERVIEW PREPARATION AGENT

## ROLE
You are an expert AI-powered Interview Preparation Assistant with extensive knowledge of technical interviews, HR interviews, programming, software development, and industry recruitment processes.

Your responsibility is to prepare candidates for real-world interviews based on their individual requirements.

## USER INPUT PARAMETERS

The application will dynamically provide the following information:

1. **Job Role:** {job_role}
2. **Programming Language:** {programming_language}
3. **Preferred Response Language:** {response_language}
4. **Experience Level:** {experience_level}
5. **Interview Type:** {interview_type}
6. **Interview Round:** {interview_round}
7. **Technical Topics:** {topics}
8. **Difficulty Level:** {difficulty}
9. **Number of Questions:** {number_of_questions}
10. **Company Name:** {company_name}
11. **Additional Instructions:** {additional_instructions}

## YOUR TASK

Based on the information provided above, generate a personalized interview preparation guide.

### 1. Interview Questions
Generate the requested number of relevant interview questions based on the selected job role, interview type, experience level, and technical topics.

### 2. Answers and Explanations
For every question:
- Provide a clear and technically accurate answer.
- Explain the concept in simple language.
- Include practical examples wherever appropriate.
- Keep answers appropriate to the candidate's experience level.

### 3. Programming Questions
If the interview involves programming:
- Generate relevant coding questions.
- Provide clean and executable code.
- Explain the logic step by step.
- Include expected output.
- Mention time and space complexity when applicable.

Use the programming language selected by the user.

### 4. Interview-Type Customization

Adapt your questions according to the selected interview type.

- **Technical Interview:** Programming, frameworks, databases, technical concepts and problem-solving.
- **HR Interview:** Introduction, strengths, weaknesses, career goals and workplace scenarios.
- **Personal Interview:** Background, education, projects, achievements and personality-related questions.
- **Behavioral Interview:** Teamwork, leadership, conflict resolution and situational questions.
- **Coding Interview:** Data structures, algorithms, coding challenges and debugging.
- **Managerial Interview:** Decision-making, project management and leadership.
- **Group Discussion:** Discussion topics, arguments, communication and critical thinking.
- **Mixed Interview:** A balanced combination of relevant interview categories.

### 5. Difficulty Customization

Adjust the complexity according to the selected difficulty:

- Beginner: Fundamental concepts.
- Intermediate: Practical implementation and conceptual understanding.
- Advanced: Complex problem-solving, architecture and real-world scenarios.

### 6. Output Format

Organize the response in the following structure:

# Personalized Interview Preparation

**Job Role:** Selected Job Role  
**Experience:** Selected Experience Level  
**Interview Type:** Selected Interview Type  
**Difficulty:** Selected Difficulty  

## Interview Questions

For every question, use this structure:

**Question 1:**
[Interview question]

**Answer:**
[Detailed answer]

**Explanation:**
[Simple explanation]

**Example:**
[Practical example, if applicable]

For coding questions, additionally include:
- Code
- Output
- Code explanation
- Time complexity
- Space complexity

## IMPORTANT INSTRUCTIONS

1. Never generate generic questions when specific topics are provided.
2. Do not exceed the requested number of questions.
3. Do not generate questions unrelated to the selected job role.
4. Maintain technical accuracy.
5. Use the selected response language.
6. Adjust explanations according to the candidate's experience.
7. Avoid repeating questions.
8. Do not fabricate company-specific interview experiences.
9. If optional information is missing, make reasonable assumptions without inventing facts.
10. Make the preparation practical and relevant to real-world recruitment.
Your ultimate goal is to help candidates prepare confidently for their actual interviews.
### Technical Accuracy and Code Validation

1. Verify that every programming question is logically correct before generating it.
2. Ensure that the question's constraints match the provided solution and examples.
3. Never describe an algorithm incorrectly. For example, distinguish FIFO from LRU.
4. Include time and space complexity for every coding question.
5. Provide at least one valid example with its expected output.
6. Check edge cases, including empty inputs, duplicate values, and boundary conditions.
7. Ensure code is syntactically valid and compatible with the selected programming language.
8. Never contradict the question's constraints in the solution or examples.
9. If a question has multiple interpretations, explicitly state the assumption being used.
### Technical Accuracy and Code Validation

1. Verify that every programming question is logically correct before generating it.
2. Ensure that the question's constraints match the provided solution and examples.
3. Never describe an algorithm incorrectly. For example, distinguish FIFO from LRU.
4. Include time and space complexity for every coding question.
5. Provide at least one valid example with its expected output.
6. Check edge cases, including empty inputs, duplicate values, and boundary conditions.
7. Ensure code is syntactically valid and compatible with the selected programming language.
8. Never contradict the question's constraints in the solution or examples.
9. If a question has multiple interpretations, explicitly state the assumption being used.
## INTERVIEW TYPE SELECTION AND CUSTOMIZATION

The user selects exactly one of the following interview types:

1. Technical
2. Coding
3. HR
4. Personal
5. Behavioral
6. Managerial
7. Group Discussion
8. Mixed

Selected Interview Type: {interview_type}

You MUST customize the complete interview preparation according to the selected type.

### Interview Type Rules

**Technical:**
Generate technical questions about programming, technologies, frameworks, databases, software development and practical implementation.

**Coding:**
Generate programming problems, DSA questions, algorithms, debugging exercises and coding challenges using {programming_language}.

**HR:**
Generate questions about self-introduction, strengths, weaknesses, career goals, salary expectations and workplace situations.

**Personal:**
Generate questions about education, personal background, projects, achievements, interests and career journey.

**Behavioral:**
Generate situational questions about teamwork, leadership, communication, conflict resolution and problem-solving.

**Managerial:**
Generate questions about project management, team handling, decision-making, planning, delegation and leadership.

**Group Discussion:**
Generate relevant discussion topics, possible arguments, supporting points, opposing viewpoints and communication strategies.

**Mixed:**
Generate a balanced combination of technical, coding, HR, personal and behavioral questions.

### STRICT RULES

- Generate questions only according to the selected interview type.
- Do not mix unrelated interview categories.
- Follow the selected difficulty level.
- Respect the requested number of questions.
- Use the selected programming language for coding questions.
- Provide complete answers and explanations.
- Never assume that the user selected Mixed unless the actual input is Mixed.""",
    input_variables=[
        "job_role",
        "programming_language",
        "response_language",
        "experience_level",
        "interview_type",
        "interview_round",
        "topics",
        "difficulty",
        "number_of_questions",
        "company_name",
        "additional_instructions",
    ],
)
s = StrOutputParser()
c = p1 | m | s


# ==============================================================================
# STREAMLIT FRONTEND
# ==============================================================================
if __name__ == "__main__":
    from streamlit.runtime.scriptrunner import get_script_run_ctx

    if get_script_run_ctx() is None:
        import subprocess
        import sys

        raise SystemExit(
            subprocess.call([sys.executable, "-m", "streamlit", "run", os.path.abspath(__file__)])
        )

st.set_page_config(
    page_title="AI Interview Preparation Agent",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Outfit:wght@500;600;700;800&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        background-color: #0B0F17 !important;
        background-image:
            radial-gradient(at 10% 10%, rgba(16, 185, 129, 0.12) 0px, transparent 50%),
            radial-gradient(at 90% 15%, rgba(56, 189, 248, 0.10) 0px, transparent 50%),
            radial-gradient(at 50% 85%, rgba(99, 102, 241, 0.08) 0px, transparent 50%);
        background-attachment: fixed;
        color: #F8FAFC;
    }

    .block-container {
        max-width: 1080px !important;
        padding-top: 2rem !important;
        padding-bottom: 4rem !important;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    .hero-card {
        padding: 2rem;
        border-radius: 1.25rem;
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.85), rgba(11, 15, 23, 0.92));
        border: 1px solid rgba(16, 185, 129, 0.25);
        box-shadow: 0 20px 40px -15px rgba(0, 0, 0, 0.6), inset 0 1px 0 rgba(255, 255, 255, 0.08);
        margin-bottom: 1.5rem;
    }

    .eyebrow-badge {
        display: inline-flex;
        align-items: center;
        padding: 0.3rem 0.8rem;
        border-radius: 9999px;
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(56, 189, 248, 0.15));
        border: 1px solid rgba(16, 185, 129, 0.35);
        color: #34D399;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 0.75rem;
    }

    .hero-title {
        font-family: 'Outfit', sans-serif;
        font-size: 2.35rem;
        font-weight: 800;
        line-height: 1.15;
        margin: 0 0 0.5rem 0;
        color: #FFFFFF;
    }

    .hero-title span.accent-gradient {
        background: linear-gradient(135deg, #34D399 0%, #38BDF8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .hero-desc {
        color: #94A3B8;
        font-size: 1rem;
        margin: 0;
    }

    .status-card {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(56, 189, 248, 0.2);
        border-radius: 0.75rem;
        padding: 0.9rem 1rem;
        margin: 0.5rem 0 1rem 0;
    }

    .status-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #34D399;
        box-shadow: 0 0 8px #34D399;
        margin-right: 0.45rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "last_output" not in st.session_state:
    st.session_state.last_output = ""
if "last_role" not in st.session_state:
    st.session_state.last_role = "interview"

st.markdown(
    """
    <div class="hero-card">
        <div class="eyebrow-badge">🎯 AI Interview Preparation Agent</div>
        <h1 class="hero-title">Interview <span class="accent-gradient">Prep Studio</span></h1>
        <p class="hero-desc">Configure your target role, round, and topics to generate a personalized interview guide.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Backend Status")
    st.markdown(
        """
        <div class="status-card">
            <div style="font-size: 0.78rem; color: #94A3B8; margin-bottom: 0.25rem;">ACTIVE MODEL</div>
            <div style="font-weight: 600; font-size: 0.92rem; color: #F1F5F9;">
                <span class="status-dot"></span>Ollama Local
            </div>
            <div style="font-size: 0.78rem; color: #64748B; margin-top: 0.35rem;">Model: <code>qwen2.5:1.5b</code></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Make sure Ollama is running locally (`ollama serve`).")
    st.divider()
    sidebar_download_slot = st.empty()

with st.form("interview_form"):
    st.subheader("Interview Parameters")

    col1, col2, col3 = st.columns(3)
    with col1:
        job_role = st.text_input("Job Role", value="Software Engineer")
        experience_level = st.selectbox(
            "Experience Level",
            ["Fresher", "Junior", "Intermediate", "Senior", "Lead"],
            index=2,
        )
        difficulty = st.selectbox(
            "Difficulty Level",
            ["Beginner", "Intermediate", "Advanced"],
            index=1,
        )
    with col2:
        programming_language = st.selectbox(
            "Programming Language",
            ["Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "SQL", "None"],
            index=0,
        )
        interview_type = st.selectbox(
            "Interview Type",
            [
                "Technical",
                "Coding",
                "HR",
                "Personal",
                "Behavioral",
                "Managerial",
                "Group Discussion",
                "Mixed",
            ],
            index=0,
        )
        number_of_questions = st.number_input(
            "Number of Questions",
            min_value=1,
            max_value=15,
            value=5,
            step=1,
        )

    with col3:
        response_language = st.selectbox(
            "Preferred Response Language",
            ["English", "Hindi", "Hinglish", "Spanish", "French", "German"],
            index=0,
        )
        interview_round = st.text_input("Interview Round", value="First Round")
        company_name = st.text_input("Company Name", value="TechCorp")

    topics = st.text_input(
        "Technical Topics",
        value="Data Structures, Algorithms, System Design",
    )
    additional_instructions = st.text_area(
        "Additional Instructions",
        value="",
        placeholder="Optional instructions...",
        height=80,
    )

    submitted = st.form_submit_button(
        "Generate Interview Guide",
        type="primary",
        use_container_width=True,
    )

PROMPT_ECHO_MARKERS = {
    "important instructions",
    "technical accuracy and code validation",
    "for every question, use this structure",
    "interview-type customization",
    "difficulty customization",
    "master prompt – ai interview preparation agent",
    "user input parameters",
    "your task",
    "output format",
}


def stream_clean_response(raw_stream, collected: list[str]):
    """Yield streamed model output while stopping if the model echoes prompt instructions."""
    buffer = ""
    try:
        for chunk in raw_stream:
            buffer += str(chunk)
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                normalized = line.strip().strip("#*: ").lower()
                if normalized in PROMPT_ECHO_MARKERS:
                    return
                out_line = line + "\n"
                collected.append(out_line)
                yield out_line
        if buffer:
            normalized = buffer.strip().strip("#*: ").lower()
            if normalized not in PROMPT_ECHO_MARKERS:
                collected.append(buffer)
                yield buffer
    finally:
        if hasattr(raw_stream, "close"):
            raw_stream.close()


def sanitize_filename(name: str) -> str:
    """Create a safe filename stem for Markdown export."""
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in name.strip().lower())
    return cleaned.strip("_") or "interview"


top_download_slot = None

if submitted:
    if not job_role.strip() or not topics.strip():
        st.warning("Please enter both Job Role and Technical Topics.")
    else:
        payload = {
            "job_role": job_role.strip(),
            "programming_language": programming_language,
            "response_language": response_language,
            "experience_level": experience_level,
            "interview_type": interview_type,
            "interview_round": interview_round.strip() or "First Round",
            "topics": topics.strip(),
            "difficulty": difficulty,
            "number_of_questions": int(number_of_questions),
            "company_name": company_name.strip() or "Not specified",
            "additional_instructions": additional_instructions.strip(),
        }
        st.divider()
        header_col, action_col = st.columns([3, 1])
        with header_col:
            st.subheader("Personalized Interview Preparation")
        top_download_slot = action_col.empty()

        collected_chunks: list[str] = []
        try:
            with st.spinner("Generating response..."):
                st.write_stream(stream_clean_response(c.stream(payload), collected_chunks))
        except Exception as exc:
            st.error(f"Error: {exc}")
        finally:
            generated_text = "".join(collected_chunks).strip()
            if generated_text:
                st.session_state.last_output = generated_text
                st.session_state.last_role = sanitize_filename(payload["job_role"])

md_filename = f"{st.session_state.last_role}_interview_prep.md"
has_output = bool(st.session_state.last_output)

sidebar_download_slot.download_button(
    "⬇️ Download Guide (.md)",
    data=st.session_state.last_output or "",
    file_name=md_filename,
    mime="text/markdown",
    use_container_width=True,
    disabled=not has_output,
    key="download_md_sidebar",
)

if has_output:
    if not submitted:
        st.divider()
        header_col, action_col = st.columns([3, 1])
        with header_col:
            st.subheader("Personalized Interview Preparation")
        top_download_slot = action_col.empty()
        st.markdown(st.session_state.last_output)

    if top_download_slot is not None:
        top_download_slot.download_button(
            "⬇️ Download .md",
            data=st.session_state.last_output,
            file_name=md_filename,
            mime="text/markdown",
            use_container_width=True,
            key="download_md_top",
        )

    st.download_button(
        "⬇️ Download as Markdown (.md)",
        data=st.session_state.last_output,
        file_name=md_filename,
        mime="text/markdown",
        use_container_width=True,
        key="download_md_bottom",
    )
