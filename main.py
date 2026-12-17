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
        .main-header {
            background: linear-gradient(135deg, #1e3a8a 0%, #0f766e 100%);
            padding: 1.6rem 2rem;
            border-radius: 16px;
            color: white;
            margin-bottom: 1.2rem;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12);
        }
        .main-header h1 {
            color: white !important;
            margin: 0 0 0.4rem 0;
            font-size: 2rem;
        }
        .main-header p {
            color: #e2e8f0;
            margin: 0;
            font-size: 1rem;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(90deg, #0f766e, #1d4ed8);
            color: white;
            border: none;
            border-radius: 10px;
            padding: 0.65rem 1.4rem;
            font-weight: 600;
        }
        .info-card {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-left: 5px solid #0f766e;
            border-radius: 12px;
            padding: 1rem 1.2rem;
            margin-bottom: 1rem;
            color: #1e293b;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="main-header">
        <h1>🛡️ SRE PRD & Case Study Analyzer Agent</h1>
        <p>Automated Software Requirements Engineering (SRE) review: detect ambiguity, missing NFRs, edge cases, and generate testable requirements.</p>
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
    st.markdown("## ⚙️ Agent Configuration")
    api_key = st.text_input(
        "Groq API Key (Free Tier)",
        type="password",
        placeholder="Paste gsk_... key here",
        help="Get a free API key from console.groq.com",
    )

    available_models = []
    if api_key.strip():
        try:
            available_models = fetch_groq_models(api_key.strip())
        except Exception as e:
            st.warning(f"Could not fetch models automatically: {e}")

    if available_models:
        model_name = st.selectbox("AI Model (Auto-Loaded)", available_models, index=0)
    else:
        model_name = st.selectbox(
            "AI Model",
            ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3-32b"],
            index=0,
        )

    st.markdown("---")
    st.markdown("### 📌 Presentation Guide")
    st.caption("1. Paste a PRD or case study.")
    st.caption("2. Select SRE analysis dimensions.")
    st.caption("3. Click **Run SRE Analysis** to inspect gaps, risks, and rewrites.")

SAMPLE_CASE_STUDY = """Case Study: Smart Campus Library & Room Booking System
Students can book study rooms online and borrow books from the library.
The system should be fast and handle peak exam traffic smoothly without crashing.
Admins can add or remove books and see usage reports.
If a student doesn't return a book on time, late fines should be calculated automatically and notifications sent.
The platform should be secure and easy for everyone to use."""

left_col, right_col = st.columns([1.35, 0.85], gap="large")

with left_col:
    st.markdown("### 📝 Case Study / PRD Input")
    uploaded_file = st.file_uploader("Upload a PRD or Case Study (.txt or .md)", type=["txt", "md"])
    default_text = uploaded_file.read().decode("utf-8") if uploaded_file else SAMPLE_CASE_STUDY

    case_study_text = st.text_area(
        "Enter or paste your PRD / Case Study:",
        value=default_text,
        height=250,
    )

with right_col:
    st.markdown("### 🎯 Analysis Focus Areas")
    analysis_options = st.multiselect(
        "Select what the agent should evaluate:",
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
        <div class="info-card">
            <strong>Tip for Class Demo:</strong> Start with the sample case study to show how vague words like <em>"fast"</em>, <em>"secure"</em>, and <em>"easy"</em> are flagged and turned into measurable SRE requirements.
        </div>
        """,
        unsafe_allow_html=True,
    )

run_btn = st.button("🚀 Run SRE Analysis", type="primary")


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
        st.warning("Please select at least one analysis focus area.")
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
            with st.spinner("Analyzing PRD / case study with AI Agent..."):
                report = analyze_with_groq(api_key.strip(), model_name, prompt)

            st.success("Analysis completed successfully!")

            m1, m2, m3 = st.columns(3)
            m1.metric("Input Length (Chars)", len(case_study_text))
            m2.metric("Focus Areas Selected", len(analysis_options))
            m3.metric("Model Used", model_name)

            st.markdown("---")
            st.markdown(report)

            st.download_button(
                label="📥 Download SRE Analysis Report (.md)",
                data=report,
                file_name="sre_prd_analysis_report.md",
                mime="text/markdown",
            )
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            st.error(f"API Error ({e.code}): {err_body}")
        except Exception as e:
            st.error(f"Analysis failed: {e}")