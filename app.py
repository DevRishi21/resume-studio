import html
import json
import os
import tempfile

import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from agents.cover_letter_agent import CoverLetterAgent
from agents.resume_agent import ResumeAgent
from utils.file_handler import FileHandler
from utils.text_processor import TextProcessor

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FAVICON_PATH = os.path.join(BASE_DIR, "assets", "favicon.ico")

st.set_page_config(
    page_title="Resume Studio",
    page_icon=FAVICON_PATH,
    layout="wide",
    initial_sidebar_state="collapsed",
)

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
JSON_MIME = "application/json"
PLACEHOLDER_KEY = "your_api_key_here"
MIN_RESUME_CHARS = 100
MIN_JOB_CHARS = 80

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700&display=swap');

:root {
    --bg: #0a0e1a;
    --surface: rgba(255, 255, 255, 0.04);
    --surface-strong: rgba(255, 255, 255, 0.08);
    --border: rgba(255, 255, 255, 0.10);
    --text: #e8ecf5;
    --muted: #9aa4bf;
    --accent: #7c5cff;
    --accent-2: #22d3ee;
    --success: #34d399;
    --danger: #f87171;
}

html, body, [class*="css"], .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp {
    background:
        radial-gradient(1100px 600px at 0% -10%, rgba(124, 92, 255, 0.22), transparent 60%),
        radial-gradient(900px 500px at 100% 0%, rgba(34, 211, 238, 0.14), transparent 60%),
        var(--bg);
    color: var(--text);
}

#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }

.stApp p, .stApp li, .stApp label, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {
    color: var(--text);
}

[data-testid="stSidebar"] {
    background: #0d1222 !important;
    border-right: 1px solid var(--border);
    box-shadow: 8px 0 40px rgba(0, 0, 0, 0.5);
}
[data-testid="stSidebar"] > div:first-child,
[data-testid="stSidebarContent"] {
    background: #0d1222 !important;
}

.block-container { padding-top: 2rem; padding-bottom: 4rem; max-width: 1280px; }

/* Hero */
.hero {
    padding: 2.6rem 2.6rem 2.2rem;
    border-radius: 28px;
    background: linear-gradient(135deg, rgba(124, 92, 255, 0.24), rgba(34, 211, 238, 0.08));
    border: 1px solid var(--border);
    box-shadow: 0 30px 80px rgba(0, 0, 0, 0.45);
    margin-bottom: 2rem;
}
.hero h1 {
    font-family: 'Playfair Display', Georgia, serif;
    font-size: 3.2rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 0.4rem 0 0.8rem 0;
    background: linear-gradient(90deg, #ffffff, #c7d2fe 55%, #67e8f9);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}
.hero-sub { color: var(--muted); font-size: 1.08rem; max-width: 720px; line-height: 1.65; margin: 0; }
.hero-pills { margin-top: 1.4rem; display: flex; flex-wrap: wrap; gap: 0.5rem; }
.hero-pills span {
    padding: 0.35rem 0.85rem; border-radius: 999px; font-size: 0.8rem; font-weight: 500;
    background: rgba(255, 255, 255, 0.06); border: 1px solid var(--border); color: var(--text);
}
.eyebrow {
    text-transform: uppercase; letter-spacing: 0.18em; font-size: 0.72rem;
    font-weight: 700; color: var(--accent-2);
}

/* Section headers */
.section-title {
    display: flex; align-items: center; gap: 0.75rem; margin: 0.5rem 0 1rem 0;
}
.section-num {
    width: 34px; height: 34px; border-radius: 12px; display: inline-flex;
    align-items: center; justify-content: center; font-weight: 700; color: #0a0e1a;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
}
.section-title h2 { font-size: 1.25rem; font-weight: 700; margin: 0; color: var(--text); }

/* Cards */
.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 22px;
    padding: 1.6rem;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.30);
    margin-bottom: 1rem;
}
.card h3 { font-size: 1.05rem; font-weight: 700; margin: 0 0 0.9rem 0; color: var(--text); }
.card p { color: var(--muted); line-height: 1.7; margin: 0; }

.stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 1.5rem; }
.stat {
    background: var(--surface-strong); border: 1px solid var(--border);
    border-radius: 20px; padding: 1.2rem 1.3rem;
}
.stat-value {
    font-size: 2rem; font-weight: 800;
    background: linear-gradient(90deg, #fff, #a5b4fc);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.stat-label { color: var(--muted); font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.08em; }

/* Score ring */
.ring-wrap { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 0.5rem 0; }
.ring-label { color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.1em; margin-top: 0.4rem; }

/* Chips */
.chip {
    display: inline-block; padding: 0.32rem 0.8rem; margin: 0.2rem 0.25rem 0.2rem 0;
    border-radius: 999px; font-size: 0.82rem; font-weight: 500; border: 1px solid var(--border);
}
.chip.match { background: rgba(52, 211, 153, 0.12); color: #6ee7b7; border-color: rgba(52, 211, 153, 0.35); }
.chip.miss { background: rgba(248, 113, 113, 0.10); color: #fca5a5; border-color: rgba(248, 113, 113, 0.35); }
.chip.neutral { background: rgba(124, 92, 255, 0.14); color: #c4b5fd; border-color: rgba(124, 92, 255, 0.35); }

/* Experience and bullets */
.exp-card {
    background: var(--surface-strong); border: 1px solid var(--border);
    border-radius: 18px; padding: 1.2rem 1.4rem; margin-bottom: 0.9rem;
}
.exp-title { font-weight: 700; font-size: 1.05rem; color: var(--text); }
.exp-meta { color: var(--accent-2); font-size: 0.85rem; margin-bottom: 0.6rem; }
.exp-card ul { margin: 0.3rem 0 0 1.1rem; color: var(--muted); }
.exp-card li { margin-bottom: 0.3rem; line-height: 1.6; }

.bullet-item {
    display: flex; gap: 1rem; align-items: flex-start;
    background: var(--surface-strong); border: 1px solid var(--border);
    border-radius: 16px; padding: 1rem 1.2rem; margin-bottom: 0.7rem;
}
.bullet-index {
    min-width: 30px; height: 30px; border-radius: 10px; display: inline-flex;
    align-items: center; justify-content: center; font-weight: 700; font-size: 0.85rem;
    color: #0a0e1a; background: linear-gradient(135deg, var(--accent), var(--accent-2));
}
.bullet-text { color: var(--text); line-height: 1.6; }

/* Cover letter paper */
.letter-paper {
    background: #fdfcf8; color: #1f2430; border-radius: 18px;
    padding: 3rem 3.4rem; font-family: 'Playfair Display', Georgia, serif;
    font-size: 1.06rem; line-height: 1.85;
    box-shadow: 0 30px 70px rgba(0, 0, 0, 0.45);
    border: 1px solid rgba(255, 255, 255, 0.5);
}
.letter-paper p { margin: 0 0 1.15rem 0; color: #1f2430; }

/* Inputs: solid dark fill so text is visible in any theme */
.stTextArea textarea, .stTextInput input {
    background: #141b2e !important;
    color: #e8ecf5 !important;
    -webkit-text-fill-color: #e8ecf5 !important;
    border: 1px solid var(--border) !important;
    border-radius: 16px !important;
    font-size: 0.97rem !important;
}
.stTextArea textarea::placeholder, .stTextInput input::placeholder {
    color: #7d88a6 !important;
    opacity: 1 !important;
}
.stTextArea textarea:focus, .stTextInput input:focus {
    border-color: rgba(124, 92, 255, 0.7) !important;
    box-shadow: 0 0 0 3px rgba(124, 92, 255, 0.18) !important;
}

/* File uploader drop zone */
[data-testid="stFileUploader"] section {
    background: #141b2e !important;
    border: 1px dashed rgba(124, 92, 255, 0.55) !important;
    border-radius: 18px !important;
}
[data-testid="stFileUploader"] section * {
    color: #e8ecf5 !important;
}

/* Upload button: white with black text */
[data-testid="stFileUploader"] section button,
[data-testid="stFileUploader"] button {
    background: #ffffff !important;
    color: #000000 !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
}
[data-testid="stFileUploader"] section button *,
[data-testid="stFileUploader"] button * {
    color: #000000 !important;
}
[data-testid="stFileUploader"] button:hover {
    background: #e5e7eb !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 0.4rem; border-bottom: none; }
.stTabs [data-baseweb="tab"] {
    border-radius: 999px; padding: 0.45rem 1.1rem; background: transparent;
    color: var(--muted); font-weight: 600;
}
.stTabs [aria-selected="true"] {
    background: rgba(124, 92, 255, 0.18); color: var(--text) !important;
}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* Buttons */
.stButton > button, .stDownloadButton > button {
    border-radius: 14px !important; font-weight: 600 !important; padding: 0.7rem 1.2rem !important;
    border: 1px solid var(--border) !important; background: var(--surface-strong) !important;
    color: var(--text) !important; transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    transform: translateY(-1px); box-shadow: 0 10px 30px rgba(124, 92, 255, 0.25);
}
.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #7c5cff, #22d3ee) !important;
    color: #0a0e1a !important; border: none !important; font-size: 1.02rem !important;
}

.muted-note { color: var(--muted); font-size: 0.85rem; }

@media (max-width: 900px) {
    .stat-grid { grid-template-columns: repeat(2, 1fr); }
    .hero h1 { font-size: 2.3rem; }
    .letter-paper { padding: 1.8rem; }
}

@media (max-width: 768px) {
    [data-testid="stSidebar"] {
        width: 80vw !important;
        min-width: 0 !important;
        z-index: 999991 !important;
    }
    .block-container {
        padding-left: 0.9rem;
        padding-right: 0.9rem;
        padding-top: 1.2rem;
    }
    .hero { padding: 1.6rem 1.2rem 1.4rem; border-radius: 22px; }
    .hero h1 { font-size: 2.1rem; }
    .letter-paper { padding: 1.4rem; font-size: 1rem; }
}
</style>
"""


# ---------------------------------------------------------------------------
# Rendering helpers
# ---------------------------------------------------------------------------
def render(markup: str) -> None:
    """Render HTML in one line so Markdown does not treat indented lines as code blocks."""
    compact = "".join(line.strip() for line in markup.strip().splitlines())
    st.markdown(compact, unsafe_allow_html=True)


def section_header(number: int, title: str) -> None:
    render(f"""
    <div class="section-title">
        <span class="section-num">{number}</span>
        <h2>{html.escape(title)}</h2>
    </div>
    """)


def chips_html(items, kind: str) -> str:
    if not items:
        return '<p class="muted-note">None identified</p>'
    return "".join(
        f'<span class="chip {kind}">{html.escape(str(item))}</span>' for item in items
    )


def score_ring_html(score: int) -> str:
    radius = 54
    circumference = 2 * 3.14159265 * radius
    dash = circumference * score / 100
    return f"""
    <div class="ring-wrap">
        <svg viewBox="0 0 120 120" width="160" height="160">
            <defs>
                <linearGradient id="ringGradient" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stop-color="#7c5cff"/>
                    <stop offset="100%" stop-color="#22d3ee"/>
                </linearGradient>
            </defs>
            <circle cx="60" cy="60" r="{radius}" stroke="rgba(255,255,255,0.08)" stroke-width="10" fill="none"/>
            <circle cx="60" cy="60" r="{radius}" stroke="url(#ringGradient)" stroke-width="10" fill="none"
                    stroke-linecap="round" stroke-dasharray="{dash:.1f} {circumference:.1f}"
                    transform="rotate(-90 60 60)"/>
            <text x="60" y="68" text-anchor="middle" font-size="28" font-weight="800" fill="#e8ecf5">{score}</text>
        </svg>
        <div class="ring-label">Fit score</div>
    </div>
    """


def paragraphs_html(text: str) -> str:
    blocks = [block.strip() for block in text.split("\n\n") if block.strip()]
    return "".join(f"<p>{html.escape(block).replace(chr(10), '<br>')}</p>" for block in blocks)


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------
def as_dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def as_list(value) -> list:
    return value if isinstance(value, list) else []


def to_int(value, default: int = 0) -> int:
    try:
        return max(0, min(100, int(float(value))))
    except (TypeError, ValueError):
        return default


def build_file_bytes(writer, payload, suffix: str) -> bytes:
    """Use an existing FileHandler writer to produce file bytes for a download button."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        path = os.path.join(tmp_dir, f"output{suffix}")
        writer(payload, path)
        with open(path, "rb") as file:
            return file.read()


def load_settings() -> dict:
    api_key = get_setting("API_KEY").strip()
    if not api_key or api_key == PLACEHOLDER_KEY:
        st.error("The app is not configured with an API key. Please contact the app owner.")
        st.stop()

    try:
        temperature = float(get_setting("TEMPERATURE", "0.7"))
    except ValueError:
        temperature = 0.7

    return {
        "api_key": api_key,
        "model": get_setting("MODEL_NAME", "nvidia/nemotron-3-ultra-550b-a55b"),
        "temperature": temperature,
        "base_url": get_setting("BASE_URL", "https://integrate.api.nvidia.com/v1"),
    }


@st.cache_resource(show_spinner=False)
def get_llm(api_key: str, model: str, temperature: float, base_url):
    kwargs = {
        "model_name": model,
        "temperature": temperature,
        "openai_api_key": api_key,
        "max_retries": 6,      # wait out rate-limit windows and retry automatically
        "max_tokens": 8192,    # reasoning tokens count toward this limit, so keep it high
    }
    if base_url:
        kwargs["openai_api_base"] = base_url
    return ChatOpenAI(**kwargs)

def get_setting(name: str, default: str = "") -> str:
    """Read from Streamlit secrets (on Streamlit Cloud) first, then from .env / environment."""
    try:
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        # No secrets file exists locally, so st.secrets cannot be read
        pass
    return os.getenv(name, default)

# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------
def run_pipeline(resume_text: str, job_description: str, llm) -> dict:
    resume_agent = ResumeAgent(llm)
    cover_letter_agent = CoverLetterAgent(llm)

    with st.status("Crafting your application...", expanded=True) as status:
        st.write("Analyzing your resume against the role")
        analysis = resume_agent.analyze_resume(resume_text, job_description)
        analysis_dict = analysis if isinstance(analysis, dict) else {"analysis": analysis}

        st.write("Writing and polishing your cover letter")
        cover_letter = cover_letter_agent.generate_optimized_cover_letter(resume_text, job_description)

        st.write("Preparing your downloadable documents")
        results = {
            "analysis": analysis_dict,
            "cover_letter": cover_letter,
            "analysis_json": json.dumps(analysis_dict, indent=2, ensure_ascii=False).encode("utf-8"),
            "analysis_docx": build_file_bytes(FileHandler.create_word_document, analysis_dict, ".docx"),
            "cover_letter_docx": build_file_bytes(FileHandler.create_cover_letter_doc, cover_letter, ".docx"),
        }

        status.update(label="Analysis Completed", state="complete", expanded=False)

    return results


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------
def render_sidebar(settings: dict) -> None:
    with st.sidebar:
        render("""
        <div class="eyebrow">Resume Studio</div>
        <h3 style="margin-top:0.3rem;">Your career toolkit</h3>
        """)
        st.markdown("---")
        st.markdown("**How it works**")
        st.markdown(
            "1. Add your resume as a file or paste it.\n"
            "2. Paste the job description.\n"
            "3. Generate your fit analysis, bullet points and cover letter."
        )
        # st.markdown("---")
        # st.markdown("**Model**")
        # st.caption(f"{settings['model']} · temperature {settings['temperature']}")
        st.markdown("---")
        if st.button("Start over", use_container_width=True):
            st.session_state.pop("results", None)
            st.rerun()


def render_hero() -> None:
    render("""
    <div class="hero">
        <div class="eyebrow"></div>
        <h1>Resume Studio</h1>
        <p class="hero-sub">
            Turn your resume and a job description into a precise fit analysis,
            sharper bullet points and a cover letter that reads like you wrote it at your best.
        </p>
        <div class="hero-pills">
            <span>Fit analysis</span>
            <span>ATS-ready letter</span>
            <span>Tone matching</span>
            <span>Word and JSON export</span>
        </div>
    </div>
    """)


def read_resume_input() -> str:
    upload_tab, paste_tab = st.tabs(["Upload file", "Paste text"])

    with upload_tab:
        uploaded = st.file_uploader(
            "Upload your resume",
            type=["pdf", "docx", "txt"],
            label_visibility="collapsed",
        )
        if uploaded is not None:
            try:
                return TextProcessor.extract_text(uploaded.getvalue(), uploaded.name)
            except Exception as exc:
                st.error(f"Could not read this file: {exc}")
                return ""

    with paste_tab:
        pasted = st.text_area(
            "Paste your resume",
            height=260,
            placeholder="Paste the full text of your resume here...",
            label_visibility="collapsed",
        )
        return pasted or ""


def render_inputs():
    left, right = st.columns([1, 1], gap="large")

    with left:
        section_header(1, "Your resume")
        resume_text = read_resume_input()

    with right:
        section_header(2, "Target role")
        job_description = st.text_area(
            "Paste the job description",
            height=330,
            placeholder="Paste the full job description here...",
            label_visibility="collapsed",
        )

    st.write("")
    generate = st.button("Start Crafting", type="primary", use_container_width=True)
    return generate, resume_text or "", job_description or ""


def render_stats(analysis: dict) -> None:
    fit = as_dict(analysis.get("fit_score"))
    score = to_int(fit.get("score"))
    matched = len(as_list(fit.get("matched_skills")))
    missing = len(as_list(fit.get("missing_skills")))
    bullets = len(as_list(analysis.get("tailored_bullet_points")))

    render(f"""
    <div class="stat-grid">
        <div class="stat"><div class="stat-value">{score}</div><div class="stat-label">Fit score</div></div>
        <div class="stat"><div class="stat-value">{matched}</div><div class="stat-label">Matched skills</div></div>
        <div class="stat"><div class="stat-value">{missing}</div><div class="stat-label">Skill gaps</div></div>
        <div class="stat"><div class="stat-value">{bullets}</div><div class="stat-label">Tailored bullets</div></div>
    </div>
    """)


def render_fit_tab(analysis: dict) -> None:
    fit = as_dict(analysis.get("fit_score"))
    score = to_int(fit.get("score"))
    summary = html.escape(str(fit.get("summary", "")))

    left, right = st.columns([1, 2], gap="large")
    with left:
        render(f'<div class="card">{score_ring_html(score)}</div>')
    with right:
        render(f"""
        <div class="card">
            <h3>Summary</h3>
            <p>{summary or "No summary was generated."}</p>
        </div>
        """)
        render(f"""
        <div class="card">
            <h3>Matched skills</h3>
            {chips_html(as_list(fit.get("matched_skills")), "match")}
        </div>
        """)
        render(f"""
        <div class="card">
            <h3>Skill gaps</h3>
            {chips_html(as_list(fit.get("missing_skills")), "miss")}
        </div>
        """)

    requirements = as_dict(analysis.get("job_requirements"))
    if requirements:
        with st.expander("What the role is asking for"):
            for group, items in requirements.items():
                label = group.replace("_", " ").title()
                render(f"""
                <div class="card">
                    <h3>{html.escape(label)}</h3>
                    {chips_html(as_list(items) if isinstance(items, list) else [items], "neutral")}
                </div>
                """)


def render_skills_tab(analysis: dict) -> None:
    skills = as_dict(analysis.get("skills_analysis"))
    if skills:
        columns = st.columns(2, gap="large")
        for index, (group, items) in enumerate(skills.items()):
            label = group.replace("_", " ").title()
            values = as_list(items) if isinstance(items, list) else [items]
            with columns[index % 2]:
                render(f"""
                <div class="card">
                    <h3>{html.escape(label)}</h3>
                    {chips_html(values, "neutral")}
                </div>
                """)

    st.markdown("#### Experience")
    experiences = as_list(analysis.get("experience_analysis"))
    if not experiences:
        st.caption("No experience entries were extracted.")

    for job in experiences:
        job = as_dict(job)
        title = html.escape(str(job.get("job_title", "Role")))
        company = html.escape(str(job.get("company", "")))
        duration = html.escape(str(job.get("duration", "")))
        responsibilities = "".join(
            f"<li>{html.escape(str(item))}</li>" for item in as_list(job.get("responsibilities"))
        )
        achievements = "".join(
            f"<li>{html.escape(str(item))}</li>" for item in as_list(job.get("achievements"))
        )
        render(f"""
        <div class="exp-card">
            <div class="exp-title">{title}</div>
            <div class="exp-meta">{company}{' · ' if company and duration else ''}{duration}</div>
            {f'<ul>{responsibilities}</ul>' if responsibilities else ''}
            {f'<ul>{achievements}</ul>' if achievements else ''}
        </div>
        """)


def render_bullets_tab(analysis: dict) -> None:
    bullets = as_list(analysis.get("tailored_bullet_points"))
    if not bullets:
        st.caption("No bullet points were generated.")
        return

    st.markdown(
        '<p class="muted-note">Tailored to this role. Edit each line to match your own voice before using it.</p>',
        unsafe_allow_html=True,
    )
    for index, bullet in enumerate(bullets, start=1):
        render(f"""
        <div class="bullet-item">
            <span class="bullet-index">{index}</span>
            <span class="bullet-text">{html.escape(str(bullet))}</span>
        </div>
        """)


def render_cover_letter_tab(cover_letter: str, results: dict) -> None:
    render(f'<div class="letter-paper">{paragraphs_html(cover_letter)}</div>')
    st.write("")
    with st.expander("Edit the letter as plain text"):
        st.text_area("Cover letter text", value=cover_letter, height=320, key="letter_editor")


def render_downloads(results: dict) -> None:
    st.markdown("#### Download")
    col1, col2, col3 = st.columns(3, gap="medium")
    with col1:
        st.download_button(
            "Analysis (Word)",
            data=results["analysis_docx"],
            file_name="resume_analysis.docx",
            mime=DOCX_MIME,
            use_container_width=True,
        )
    with col2:
        st.download_button(
            "Cover letter (Word)",
            data=results["cover_letter_docx"],
            file_name="cover_letter.docx",
            mime=DOCX_MIME,
            use_container_width=True,
        )
    with col3:
        st.download_button(
            "Analysis (JSON)",
            data=results["analysis_json"],
            file_name="resume_analysis.json",
            mime=JSON_MIME,
            use_container_width=True,
        )


def render_results(results: dict) -> None:
    analysis = results["analysis"]

    st.write("")
    render("""
    <div class="section-title">
        <span class="section-num">3</span>
        <h2>Your application kit</h2>
    </div>
    """)

    render_stats(analysis)

    fit_tab, skills_tab, bullets_tab, letter_tab = st.tabs(
        ["Fit overview", "Skills and experience", "Resume bullets", "Cover letter"]
    )
    with fit_tab:
        render_fit_tab(analysis)
    with skills_tab:
        render_skills_tab(analysis)
    with bullets_tab:
        render_bullets_tab(analysis)
    with letter_tab:
        render_cover_letter_tab(results["cover_letter"], results)

    st.write("")
    render_downloads(results)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    settings = load_settings()
    llm = get_llm(settings["api_key"], settings["model"], settings["temperature"], settings["base_url"])

    render_sidebar(settings)
    render_hero()

    generate, resume_text, job_description = render_inputs()

    if generate:
        if len(resume_text.strip()) < MIN_RESUME_CHARS:
            st.warning("Please upload or paste a complete resume to continue.")
        elif len(job_description.strip()) < MIN_JOB_CHARS:
            st.warning("Please paste the full job description to continue.")
        else:
            try:
                st.session_state["results"] = run_pipeline(resume_text, job_description, llm)
            except Exception as exc:
                st.session_state.pop("results", None)
                st.error(f"Something went wrong while generating your application: {exc}")

    if "results" in st.session_state:
        render_results(st.session_state["results"])


main()
