import json
import urllib.error
import urllib.request
import streamlit as st

st.set_page_config(
    page_title="SRE Requirements & Case Study Analyzer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #f8fafc;
            color: #0f172a;
        }
        [data-testid="stSidebar"] {
            background-color: #ffffff;
            border-right: 1px solid #e2e8f0;
        }
        .main-header {
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #0f766e 100%);
            padding: 1.8rem 2.2rem;
            border-radius: 14px;
            color: #ffffff;
            margin-bottom: 1.5rem;
            border: 1px solid rgba(255, 255, 255, 0.08);
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.12);
        }
        .main-header h1 {
            color: #ffffff !important;
            margin: 0 0 0.45rem 0;
            font-size: 1.95rem;
            font-weight: 700;
            letter-spacing: -0.02em;
        }
        .main-header p {
            color: #e2e8f0;
            margin: 0;
            font-size: 0.98rem;
            line-height: 1.5;
        }
        .section-card {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 1.1rem 1.25rem;
            margin-top: 0.75rem;
            color: #334155;
            font-size: 0.92rem;
            line-height: 1.55;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        .section-card strong {
            color: #0f172a;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(90deg, #1e3a8a 0%, #0f766e 100%);
            color: #ffffff;
            border: none;
            border-radius: 10px;
            padding: 0.65rem 1.6rem;
            font-weight: 600;
            letter-spacing: 0.01em;
            transition: all 0.2s ease;
        }
        .stButton > button[kind="primary"]:hover {
            opacity: 0.92;
            box-shadow: 0 6px 16px rgba(15, 118, 110, 0.25);
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="main-header">
        <h1>SRE PRD & Case Study Analyzer</h1>
        <p>Automated Software Requirements Engineering (SRE) review platform for identifying ambiguity, missing non-functional requirements, edge cases, and generating testable acceptance criteria.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=300, show_spinner=False)
def fetch_groq_models(key: str) -> list[str]:
    url = "https://api.groq.com/openai/v1/models"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {key}",
            "User-Agent": "SRE-PRD-Analyzer/1.0",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        models = [
            m["id"]
            for m in data.get("data", [])
            if not any(x in m["id"].lower() for x in ["whisper", "guard", "tts", "orpheus"])
        ]
        return sorted(models)


with st.sidebar:
    st.markdown("## Configuration")
    api_key = st.text_input(
        "Groq API Key",
        type="password",
        placeholder="Paste gsk_... key here",
        help="API keys are processed at runtime and never stored in the repository.",
    )

    available_models = []
    if api_key.strip():
        try:
            available_models = fetch_groq_models(api_key.strip())
        except Exception as e:
            st.warning(f"Could not fetch models automatically: {e}")

    if available_models:
        model_name = st.selectbox("Model (Auto-Loaded)", available_models, index=0)
    else:
        model_name = st.selectbox(
            "Model",
            ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3-32b"],
            index=0,
        )

    st.markdown("---")
    st.caption("Security Notice: Your API key is used strictly for the active session request and is not logged or saved.")

SAMPLE_CASE_STUDY = """Case Study: Smart Campus Library & Room Booking System
Students can book study rooms online and borrow books from the library.
The system should be fast and handle peak exam traffic smoothly without crashing.
Admins can add or remove books and see usage reports.
If a student doesn't return a book on time, late fines should be calculated automatically and notifications sent.
The platform should be secure and easy for everyone to use."""

left_col, right_col = st.columns([1.35, 0.85], gap="large")

with left_col:
    st.markdown("### PRD / Case Study Input")
    uploaded_file = st.file_uploader("Upload a specification document (.txt or .md)", type=["txt", "md"])
    default_text = uploaded_file.read().decode("utf-8") if uploaded_file else SAMPLE_CASE_STUDY

    case_study_text = st.text_area(
        "Document Content:",
        value=default_text,
        height=260,
    )

with right_col:
    st.markdown("### Analysis Dimensions")
    analysis_options = st.multiselect(
        "Select evaluation criteria:",
        [
            "Requirement Classification (Clear / Ambiguous / Incomplete / Conflicting)",
            "Missing Functional & Non-Functional Requirements (Security, Scale, Reliability, Edge Cases)",
            "Testable & Measurable Requirement Rewrites",
            "SRE Reliability Risks, SLAs/SLOs & Clarifying Questions",
        ],
        default=[
            "Requirement Classification (Clear / Ambiguous / Incomplete / Conflicting)",
            "Missing Functional & Non-Functional Requirements (Security, Scale, Reliability, Edge Cases)",
            "Testable & Measurable Requirement Rewrites",
            "SRE Reliability Risks, SLAs/SLOs & Clarifying Questions",
        ],
    )

    st.markdown(
        """
        <div class="section-card">
            <strong>Report Coverage</strong><br>
            The analyzer audits each requirement for precision, highlights missing reliability and security constraints, proposes measurable acceptance criteria, and recommends baseline SLAs/SLOs with stakeholder follow-up questions.
        </div>
        """,
        unsafe_allow_html=True,
    )

run_btn = st.button("Run SRE Analysis", type="primary")


def analyze_with_groq(key: str, model: str, prompt_text: str) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are a Principal Software Requirements Engineer & Site Reliability Engineer (SRE). Provide structured, thorough, and clear Markdown reports.",
            },
            {"role": "user", "content": prompt_text},
        ],
        "temperature": 0.3,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "User-Agent": "SRE-PRD-Analyzer/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]


if run_btn:
    if not api_key.strip():
        st.error("Please enter your **Groq API Key** (`gsk_...`) in the left sidebar first.")
    elif not case_study_text.strip():
        st.warning("Please enter or upload a PRD / case study first.")
    elif not analysis_options:
        st.warning("Please select at least one analysis dimension.")
    else:
        prompt = f"""Analyze the following PRD or Case Study thoroughly from a Software Requirements Engineering (SRE) perspective.

Focus areas requested:
{chr(10).join(f"- {opt}" for opt in analysis_options)}

Structure your response cleanly with clear headings, bullet points, and markdown tables:
1. **Executive Summary & System Scope**
2. **Requirement-by-Requirement Audit**: Classify each requirement (Clear/Testable, Ambiguous, Vague, Incomplete, or Potentially Conflicting) and explain why.
3. **Gaps, Edge Cases & Missing NFRs**: Highlight missing functional flows, concurrency/race conditions, authentication/authorization, error handling, retries/timeouts, backups, and observability.
4. **Rewritten Testable Requirements & Acceptance Criteria**: Provide crisp, verifiable requirements with concrete thresholds/metrics.
5. **SRE Risks, Suggested SLAs/SLOs & Stakeholder Questions**

PRD / Case Study:
\"\"\"
{case_study_text}
\"\"\"
"""
        try:
            with st.spinner("Analyzing specification..."):
                report = analyze_with_groq(api_key.strip(), model_name, prompt)

            st.success("Analysis completed successfully.")

            m1, m2, m3 = st.columns(3)
            m1.metric("Input Length (Chars)", len(case_study_text))
            m2.metric("Dimensions Evaluated", len(analysis_options))
            m3.metric("Model Used", model_name)

            st.markdown("---")
            st.markdown(report)

            st.download_button(
                label="Download SRE Analysis Report (.md)",
                data=report,
                file_name="sre_prd_analysis_report.md",
                mime="text/markdown",
            )
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            st.error(f"API Error ({e.code}): {err_body}")
        except Exception as e:
            st.error(f"Analysis failed: {e}")
