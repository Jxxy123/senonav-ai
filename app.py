from __future__ import annotations

import html
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from services.ai_navigator import analyze_report
from services.hospital_matcher import match_hospitals
from services.passport import generate_care_passport
from services.report_reader import parse_uploaded_files

load_dotenv()

st.set_page_config(
    page_title="SenoNav AI | Care Navigation",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

:root {
  --ink: #16202a;
  --muted: #607080;
  --rose: #a9345f;
  --rose-dark: #7c2044;
  --rose-soft: #fff1f5;
  --navy: #102a43;
  --mint: #e8f7f2;
  --line: #e7eaf0;
  --panel: #ffffff;
  --bg: #f7f8fb;
}

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'Manrope', sans-serif !important; letter-spacing: -0.03em; }
.stApp { background: linear-gradient(180deg, #fbfafc 0%, var(--bg) 100%); color: var(--ink); }
.block-container { padding-top: 1.2rem; padding-bottom: 4rem; max-width: 1420px; }
[data-testid="stSidebar"] { background: #111d2c; }
[data-testid="stSidebar"] * { color: #f7f9fc; }
[data-testid="stSidebar"] .stTextInput input,
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div { background: #1a2a3d; color: white; border-color: #31455d; }

.hero {
  border-radius: 28px;
  padding: 34px 38px;
  color: white;
  background:
    radial-gradient(circle at 90% 15%, rgba(255,255,255,.16), transparent 28%),
    linear-gradient(125deg, #102a43 0%, #7c2044 58%, #b63f6c 100%);
  box-shadow: 0 24px 70px rgba(30, 39, 60, .18);
  margin-bottom: 18px;
}
.hero-kicker { text-transform: uppercase; letter-spacing: .16em; font-size: .75rem; font-weight: 700; opacity: .82; }
.hero h1 { font-size: 3rem; margin: .35rem 0 .45rem; color: white; }
.hero p { font-size: 1.05rem; max-width: 760px; opacity: .92; margin: 0; line-height: 1.65; }
.hero-badges { margin-top: 20px; display: flex; flex-wrap: wrap; gap: 10px; }
.hero-badge { border: 1px solid rgba(255,255,255,.24); background: rgba(255,255,255,.11); padding: 8px 12px; border-radius: 999px; font-size: .82rem; }

.stepbar { display:grid; grid-template-columns: repeat(4,1fr); gap:10px; margin: 18px 0; }
.step { background:white; border:1px solid var(--line); border-radius:16px; padding:14px 16px; box-shadow:0 8px 22px rgba(16,42,67,.05); }
.step strong { display:block; font-size:.78rem; color:var(--rose); text-transform:uppercase; letter-spacing:.08em; }
.step span { display:block; margin-top:4px; font-weight:700; color:var(--navy); }

.panel { background:var(--panel); border:1px solid var(--line); border-radius:22px; padding:22px; box-shadow:0 12px 34px rgba(16,42,67,.06); }
.eyebrow { text-transform:uppercase; letter-spacing:.12em; color:var(--rose); font-size:.72rem; font-weight:800; }
.muted { color:var(--muted); line-height:1.6; }
.metric-card { background:white; border:1px solid var(--line); border-radius:20px; padding:18px; min-height:132px; box-shadow:0 10px 28px rgba(16,42,67,.05); }
.metric-value { font-family:'Manrope'; font-size:2rem; font-weight:800; color:var(--navy); }
.metric-label { color:var(--muted); font-size:.84rem; margin-top:4px; }
.status-live { color:#157f5b; background:#e9f8f2; border:1px solid #c7ecdf; padding:7px 11px; border-radius:999px; font-size:.8rem; font-weight:700; }
.status-fallback { color:#8a5b00; background:#fff7dd; border:1px solid #f2dfa0; padding:7px 11px; border-radius:999px; font-size:.8rem; font-weight:700; }

.evidence { border-left:4px solid var(--rose); background:#fff9fb; padding:15px 17px; border-radius:0 16px 16px 0; margin:10px 0; }
.evidence .quote { color:#4e5d6b; font-style:italic; margin-top:8px; }
.chip { display:inline-block; padding:6px 10px; border-radius:999px; background:#eef2f7; color:#34475b; font-size:.76rem; margin:3px 4px 3px 0; }
.chip.ok { background:#e9f8f2; color:#16654d; }
.chip.warn { background:#fff2df; color:#8d5600; }

.capability-flow { display:flex; align-items:stretch; flex-wrap:wrap; gap:10px; margin:12px 0; }
.cap-node { flex:1; min-width:170px; background:#fff; border:1px solid var(--line); border-radius:16px; padding:15px; }
.cap-node.center { background:linear-gradient(135deg,#fff1f5,#f6f1ff); border-color:#ead3df; }

.hospital { border:1px solid var(--line); border-radius:18px; padding:18px; margin:12px 0; background:white; }
.hospital-top { display:flex; justify-content:space-between; gap:14px; align-items:flex-start; }
.score { min-width:68px; height:68px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-weight:800; color:white; background:linear-gradient(145deg,#102a43,#a9345f); }
.small { font-size:.8rem; color:var(--muted); }
.safety { border:1px solid #f0d6df; background:#fff6f8; border-radius:18px; padding:16px 18px; color:#693248; }

.stButton > button, .stDownloadButton > button {
  border-radius: 14px; border: 0; font-weight: 700; min-height: 46px;
  background: linear-gradient(120deg, #8e294f, #c14875); color: white;
  box-shadow: 0 8px 20px rgba(169,52,95,.20);
}
.stButton > button:hover, .stDownloadButton > button:hover { color:white; transform:translateY(-1px); }
div[data-testid="stFileUploader"] { border:1px dashed #d5b4c1; border-radius:18px; padding:8px; background:#fffafd; }

@media (max-width: 800px) {
  .hero { padding:25px; }
  .hero h1 { font-size:2.1rem; }
  .stepbar { grid-template-columns:1fr 1fr; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def esc(value) -> str:
    return html.escape(str(value or ""))


def readiness_score(analysis: dict) -> tuple[int, int, int]:
    confirmed = len(analysis.get("confirmed_findings", []))
    gaps = len(analysis.get("missing_or_unclear_information", []))
    total = max(confirmed + gaps, 1)
    score = round(100 * confirmed / total)
    return score, confirmed, gaps


with st.sidebar:
    st.markdown("## SenoNav AI")
    st.caption("Patient-to-care navigation workspace")
    st.markdown("---")
    patient_name = st.text_input("Patient/reference name", placeholder="Fictional demo name")
    country = st.selectbox("Current country", ["Bangladesh", "India", "United Kingdom", "United States", "Other"])
    language = st.selectbox("Preferred language", ["English", "Bangla", "Hindi", "Assamese", "Tamil", "Marathi"])
    goal = st.selectbox("Navigation goal", ["Second-opinion preparation", "Referral preparation", "Understand my reports", "Find suitable care capabilities"])
    destination = st.selectbox("Preferred destination", ["India", "Bangladesh", "No preference", "Other"])
    st.markdown("---")
    st.markdown("**Privacy for the demo**")
    st.caption("Use fictional or de-identified documents only. Do not upload names, IDs, phone numbers, addresses, or other direct identifiers.")

st.markdown(
    """
    <section class="hero">
      <div class="hero-kicker">AMD-powered breast cancer care navigation</div>
      <h1>SenoNav AI</h1>
      <p>Turn fragmented medical records into an evidence-linked Care Passport, reveal referral gaps, map the capabilities required from the next care team, and prepare for a safer human-led second opinion.</p>
      <div class="hero-badges">
        <span class="hero-badge">Evidence-linked findings</span>
        <span class="hero-badge">Referral-readiness</span>
        <span class="hero-badge">Capability matching</span>
        <span class="hero-badge">Human-in-the-loop</span>
      </div>
    </section>
    <div class="stepbar">
      <div class="step"><strong>Step 01</strong><span>Add records</span></div>
      <div class="step"><strong>Step 02</strong><span>Build evidence map</span></div>
      <div class="step"><strong>Step 03</strong><span>Match capabilities</span></div>
      <div class="step"><strong>Step 04</strong><span>Export Care Passport</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

left, right = st.columns([1.08, .92], gap="large")
with left:
    st.markdown('<div class="panel"><div class="eyebrow">Document workspace</div><h2>Build the patient record</h2><p class="muted">Upload de-identified PDF or text reports. SenoNav will preserve page markers so each extracted statement can be traced to its source.</p></div>', unsafe_allow_html=True)
    uploads = st.file_uploader("Upload reports", type=["pdf", "txt", "md"], accept_multiple_files=True, label_visibility="collapsed")
    use_sample = st.toggle("Use the fictional demonstration report", value=not bool(uploads))

with right:
    st.markdown(
        """
        <div class="panel">
          <div class="eyebrow">What SenoNav does</div>
          <h2>Navigation, not diagnosis</h2>
          <p class="muted">The system organises what the documents state, identifies absent or conflicting referral information, and suggests care-team capabilities for qualified human review.</p>
          <div class="safety"><strong>Clinical boundary</strong><br>SenoNav does not diagnose, prescribe treatment, calculate prognosis, or rank a doctor or hospital as “best.”</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

sample_path = Path(__file__).parent / "data" / "sample_report.txt"
report_text = ""
parsed_count = 0
page_count = 0
error = None

try:
    if uploads:
        report_text, parsed = parse_uploaded_files(uploads)
        parsed_count = len(parsed)
        page_count = sum(item.pages for item in parsed)
    elif use_sample:
        report_text = f"--- Document: fictional_sample_report.txt | Page 1 ---\n{sample_path.read_text(encoding='utf-8')}"
        parsed_count = 1
        page_count = 1
except Exception as exc:
    error = str(exc)

if error:
    st.error(error)

if report_text:
    with st.expander("Preview extracted text", expanded=False):
        st.text_area("Extracted text", report_text, height=260, label_visibility="collapsed")

run = st.button("Generate SenoNav Care Map", type="primary", use_container_width=True, disabled=not bool(report_text))

if run:
    context = {
        "name": patient_name,
        "country": country,
        "language": language,
        "goal": goal,
        "destination": destination,
    }
    with st.spinner("Building the evidence map and referral pathway..."):
        analysis, meta = analyze_report(report_text, context)
        matches = match_hospitals(analysis.get("hospital_requirements", []), None if destination == "No preference" else destination)
    st.session_state["analysis"] = analysis
    st.session_state["meta"] = meta
    st.session_state["matches"] = matches
    st.session_state["patient"] = context
    st.session_state["document_stats"] = {"documents": parsed_count, "pages": page_count}

analysis = st.session_state.get("analysis")
if analysis:
    meta = st.session_state["meta"]
    matches = st.session_state["matches"]
    patient = st.session_state["patient"]
    stats = st.session_state["document_stats"]
    score, confirmed_count, gap_count = readiness_score(analysis)

    st.markdown("## Patient Care Map")
    if meta.get("mode") == "live":
        st.markdown(f'<span class="status-live">LIVE AI · {esc(meta.get("provider"))} · {esc(meta.get("model"))}</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-fallback">SAFETY PREVIEW · ADD YOUR API KEY FOR LIVE AI</span>', unsafe_allow_html=True)
        with st.expander("Why live AI did not run"):
            st.code(meta.get("error", "No API key configured"))

    m1, m2, m3, m4 = st.columns(4)
    m1.markdown(f'<div class="metric-card"><div class="metric-value">{score}%</div><div class="metric-label">Referral-readiness indicator<br><small>Document completeness only</small></div></div>', unsafe_allow_html=True)
    m2.markdown(f'<div class="metric-card"><div class="metric-value">{confirmed_count}</div><div class="metric-label">Evidence-linked findings</div></div>', unsafe_allow_html=True)
    m3.markdown(f'<div class="metric-card"><div class="metric-value">{gap_count}</div><div class="metric-label">Missing or unclear items</div></div>', unsafe_allow_html=True)
    m4.markdown(f'<div class="metric-card"><div class="metric-value">{stats["documents"]}/{stats["pages"]}</div><div class="metric-label">Documents / pages processed</div></div>', unsafe_allow_html=True)

    tabs = st.tabs(["Care overview", "Evidence map", "Referral gaps", "Capability graph", "Matched centres", "Care Passport"])

    with tabs[0]:
        c1, c2 = st.columns([1.2, .8], gap="large")
        with c1:
            st.markdown('<div class="panel"><div class="eyebrow">Plain-language summary</div>', unsafe_allow_html=True)
            st.write(analysis.get("plain_language_summary", ""))
            st.markdown('</div>', unsafe_allow_html=True)
            st.markdown("### Suggested next steps")
            for index, step in enumerate(analysis.get("next_steps", []), start=1):
                st.markdown(f"**{index}.** {step}")
        with c2:
            st.markdown('<div class="panel"><div class="eyebrow">Human handoff</div><h3>Recommended care-team categories</h3>', unsafe_allow_html=True)
            for item in analysis.get("recommended_specialists", []):
                st.markdown(f"**{item.get('specialist')}**  ")
                st.caption(item.get("reason", ""))
            st.markdown('</div>', unsafe_allow_html=True)
            st.markdown("### Questions to bring")
            for question in analysis.get("questions_for_the_doctor", []):
                st.checkbox(question, value=False)

    with tabs[1]:
        st.markdown("### Trace every finding to its source")
        for item in analysis.get("confirmed_findings", []):
            st.markdown(
                f"""<div class="evidence">
                    <strong>{esc(item.get("finding"))}</strong>
                    <div class="small">{esc(item.get("document"))} · Page {esc(item.get("page"))} · Confidence: {esc(item.get("confidence"))}</div>
                    <div class="quote">“{esc(item.get("source_quote"))}”</div>
                </div>""",
                unsafe_allow_html=True,
            )

    with tabs[2]:
        st.markdown("### What is absent, unclear, or conflicting?")
        for item in analysis.get("missing_or_unclear_information", []):
            with st.container(border=True):
                st.markdown(f"**{item.get('item')}** · `{item.get('status')}`")
                st.write(item.get("why_it_matters", ""))
                st.info(item.get("next_question", ""), icon="❓")

    with tabs[3]:
        reqs = analysis.get("hospital_requirements", [])
        st.markdown("### From records to care capabilities")
        st.markdown(
            """<div class="capability-flow">
                <div class="cap-node"><div class="eyebrow">Input</div><strong>Patient records</strong><p class="small">Pathology, biomarkers, imaging and referral context</p></div>
                <div class="cap-node center"><div class="eyebrow">SenoNav reasoning</div><strong>Evidence + gap map</strong><p class="small">Confirmed, missing, unclear and conflicting information</p></div>
                <div class="cap-node"><div class="eyebrow">Output</div><strong>Care capability profile</strong><p class="small">Services a human navigator should confirm</p></div>
            </div>""",
            unsafe_allow_html=True,
        )
        st.markdown("#### Capabilities to confirm")
        st.markdown("".join(f'<span class="chip">{esc(item)}</span>' for item in reqs), unsafe_allow_html=True)

    with tabs[4]:
        st.markdown("### Explainable centre matching")
        st.caption("Matches are based on the public service capabilities in the curated dataset—not outcome claims, reviews, or a 'best hospital' ranking.")
        for hospital in matches:
            matched = "".join(f'<span class="chip ok">{esc(item)}</span>' for item in hospital["matched"])
            missing = "".join(f'<span class="chip warn">Not verified: {esc(item)}</span>' for item in hospital["missing"])
            st.markdown(
                f"""<div class="hospital">
                    <div class="hospital-top">
                      <div><h3>{esc(hospital["name"])}</h3><div class="small">{esc(hospital["city"])}, {esc(hospital["country"])} · {esc(hospital["type"])}</div></div>
                      <div class="score">{hospital["match_score"]}%</div>
                    </div>
                    <p>{matched}</p><p>{missing}</p>
                    <p class="small"><strong>{esc(hospital["verification_status"])}</strong> · Last checked {esc(hospital["last_verified"])}<br>{esc(hospital["source_note"])}</p>
                    <a href="{esc(hospital["source_url"])}" target="_blank">Open official source ↗</a>
                </div>""",
                unsafe_allow_html=True,
            )

    with tabs[5]:
        st.markdown("### Export the referral-ready Care Passport")
        st.write("The PDF includes the document summary, evidence-linked findings, unresolved referral gaps, care-team categories, doctor questions, and top capability-matched centres.")
        passport = generate_care_passport(patient, analysis, matches)
        st.download_button(
            "Download SenoNav Care Passport (PDF)",
            data=passport,
            file_name="senonav-care-passport.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
        st.markdown(f'<div class="safety"><strong>Safety notice</strong><br>{esc(analysis.get("safety_message"))}</div>', unsafe_allow_html=True)
else:
    st.info("Add a report or keep the fictional sample selected, then generate the Care Map.", icon="🧭")

st.markdown("---")
st.caption("SenoNav AI hackathon prototype · Use de-identified fictional data for demonstrations · Hospital capabilities must be reconfirmed directly before any real-world referral.")
