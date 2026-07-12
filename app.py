from __future__ import annotations

import html
from dataclasses import dataclass
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from services.ai_navigator import analyze_report
from services.hospital_matcher import match_hospitals
from services.passport import generate_care_passport
from services.readiness import calculate_readiness
from services.report_reader import ParseBundle, ParsedDocument, parse_uploaded_files


load_dotenv()

st.set_page_config(
    page_title="SenoNav AI | Breast Cancer Care Navigation",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)


CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

:root {
  --navy-950:#071422;
  --navy-900:#0c2033;
  --navy-800:#16344f;
  --ink:#122033;
  --muted:#65768a;
  --line:#dfe6ee;
  --panel:#ffffff;
  --canvas:#f4f7fa;
  --rose:#b12f62;
  --rose-2:#d45882;
  --rose-soft:#fff4f7;
  --cyan:#3fb4c5;
  --mint:#eaf8f4;
  --amber:#9a6100;
  --amber-soft:#fff7df;
  --shadow:0 18px 55px rgba(10, 29, 49, .09);
}

html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
h1,h2,h3,h4 { font-family:'Manrope',sans-serif !important; letter-spacing:-.035em; color:var(--ink); }
.stApp { background:radial-gradient(circle at 85% 2%,#fff7fa 0,transparent 24%),linear-gradient(180deg,#fbfcfd 0%,var(--canvas) 100%); color:var(--ink); }
.block-container { max-width:1450px; padding-top:1.25rem; padding-bottom:5rem; }
header[data-testid="stHeader"] { background:rgba(255,255,255,.82); backdrop-filter:blur(16px); border-bottom:1px solid rgba(223,230,238,.75); }

[data-testid="stSidebar"] { background:linear-gradient(180deg,var(--navy-950) 0%,#0e2438 100%); border-right:1px solid #213a50; }
[data-testid="stSidebar"] * { color:#f5f8fb; }
[data-testid="stSidebar"] hr { border-color:#294158; }
[data-testid="stSidebar"] .stTextInput input,
[data-testid="stSidebar"] div[data-baseweb="select"] > div { background:#142b40; color:white; border:1px solid #2f4b64; border-radius:12px; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#b8c5d1; }

.seno-brand { display:flex; align-items:center; gap:12px; margin-bottom:6px; }
.brand-mark { width:42px; height:42px; border-radius:14px; display:grid; place-items:center; color:white; font-weight:800; font-size:1.25rem; background:linear-gradient(145deg,#2da9bb,#c74675); box-shadow:0 10px 30px rgba(60,180,199,.18); }
.brand-name { font-family:'Manrope'; font-size:1.35rem; font-weight:800; }
.brand-sub { color:#aebdcc; font-size:.78rem; margin-top:-5px; }

.topbar { display:flex; justify-content:space-between; align-items:center; gap:20px; padding:7px 2px 17px; }
.product-lockup { display:flex; align-items:center; gap:12px; }
.product-lockup .mini-mark { width:34px; height:34px; border-radius:11px; display:grid; place-items:center; color:white; background:linear-gradient(145deg,var(--navy-800),var(--rose)); }
.product-lockup strong { font-family:'Manrope'; font-size:1.05rem; }
.secure-pill { display:inline-flex; align-items:center; gap:8px; padding:8px 12px; border:1px solid #d8e4eb; background:rgba(255,255,255,.82); border-radius:999px; color:#4f6678; font-size:.78rem; font-weight:600; }
.secure-dot { width:8px; height:8px; border-radius:50%; background:#2ca77a; box-shadow:0 0 0 4px rgba(44,167,122,.12); }

.hero { position:relative; overflow:hidden; border-radius:30px; padding:38px 40px; color:white; background:linear-gradient(120deg,#0a1c2e 0%,#173c58 43%,#8f2952 78%,#c74b77 100%); box-shadow:0 25px 75px rgba(10,29,49,.20); }
.hero:before { content:""; position:absolute; width:400px; height:400px; right:-90px; top:-170px; border-radius:50%; border:1px solid rgba(255,255,255,.14); box-shadow:0 0 0 45px rgba(255,255,255,.035),0 0 0 90px rgba(255,255,255,.025); }
.hero:after { content:""; position:absolute; right:35px; bottom:-100px; width:360px; height:260px; background:radial-gradient(circle,#f38ab0 0,rgba(243,138,176,.25) 24%,transparent 65%); filter:blur(8px); }
.hero-content { position:relative; z-index:2; max-width:860px; }
.hero-kicker { text-transform:uppercase; letter-spacing:.18em; font-size:.72rem; font-weight:800; color:#cceef2; }
.hero h1 { color:white; font-size:3.15rem; margin:.45rem 0 .55rem; }
.hero p { margin:0; max-width:820px; font-size:1.03rem; line-height:1.72; color:#eef5f8; }
.hero-meta { display:flex; flex-wrap:wrap; gap:9px; margin-top:22px; }
.hero-chip { border:1px solid rgba(255,255,255,.20); background:rgba(255,255,255,.10); padding:8px 12px; border-radius:999px; font-size:.78rem; font-weight:600; }

.workflow { display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:18px 0 22px; }
.workflow-step { position:relative; background:rgba(255,255,255,.9); border:1px solid var(--line); border-radius:18px; padding:16px 17px; box-shadow:0 9px 28px rgba(10,29,49,.05); }
.workflow-step .num { color:var(--rose); font-size:.72rem; font-weight:800; letter-spacing:.12em; }
.workflow-step strong { display:block; color:var(--ink); margin-top:4px; font-size:.95rem; }
.workflow-step span { color:var(--muted); font-size:.76rem; }

.med-panel { background:rgba(255,255,255,.95); border:1px solid var(--line); border-radius:24px; padding:24px; box-shadow:var(--shadow); }
.med-panel.soft { background:linear-gradient(145deg,#fff,#fff7fa); }
.eyebrow { color:var(--rose); text-transform:uppercase; letter-spacing:.14em; font-size:.7rem; font-weight:800; }
.muted { color:var(--muted); line-height:1.65; }
.boundary-card { margin-top:16px; padding:15px 16px; border:1px solid #efd4df; border-radius:17px; background:var(--rose-soft); color:#6e3048; font-size:.87rem; line-height:1.55; }

.ingest-summary { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin:10px 0 15px; }
.ingest-cell { border:1px solid var(--line); border-radius:15px; background:#fff; padding:13px 14px; }
.ingest-cell strong { font-family:'Manrope'; font-size:1.2rem; color:var(--navy-900); display:block; }
.ingest-cell span { font-size:.74rem; color:var(--muted); }
.vision-note { border-left:4px solid var(--cyan); background:#effbfc; color:#1f5c65; padding:12px 15px; border-radius:0 14px 14px 0; margin:10px 0; font-size:.84rem; }

.stButton > button, .stDownloadButton > button { min-height:48px; border-radius:14px; border:0; color:white; font-weight:800; background:linear-gradient(120deg,#9b2855,#d44f7d); box-shadow:0 10px 26px rgba(177,47,98,.22); transition:.2s ease; }
.stButton > button:hover, .stDownloadButton > button:hover { color:white; transform:translateY(-1px); box-shadow:0 13px 32px rgba(177,47,98,.28); }
.stButton > button:disabled { background:#aeb9c4; box-shadow:none; }
div[data-testid="stFileUploader"] { border:1.5px dashed #cf9fb1; border-radius:18px; background:#fffafd; padding:8px; }

.result-head { display:flex; justify-content:space-between; align-items:flex-end; gap:20px; margin-top:30px; }
.result-head h2 { margin-bottom:4px; }
.status-row { display:flex; gap:8px; flex-wrap:wrap; }
.status-live,.status-safe,.priority { display:inline-flex; align-items:center; gap:7px; padding:8px 12px; border-radius:999px; font-size:.76rem; font-weight:800; }
.status-live { background:#e8f8f2; border:1px solid #bfe8d9; color:#12684c; }
.status-safe { background:var(--amber-soft); border:1px solid #ead58d; color:#7c5200; }
.priority { background:#eff4fa; border:1px solid #d6e1eb; color:#36536c; }

.metrics { display:grid; grid-template-columns:repeat(4,1fr); gap:13px; margin:16px 0 18px; }
.metric { background:#fff; border:1px solid var(--line); border-radius:21px; padding:19px; min-height:137px; box-shadow:0 11px 32px rgba(10,29,49,.055); }
.metric-top { display:flex; justify-content:space-between; align-items:flex-start; }
.metric-icon { width:36px; height:36px; display:grid; place-items:center; border-radius:12px; background:#f2f6f9; color:var(--rose); font-weight:800; }
.metric-value { font-family:'Manrope'; font-size:2.15rem; font-weight:800; color:var(--navy-900); }
.metric-label { margin-top:8px; color:var(--muted); font-size:.82rem; line-height:1.45; }

button[data-baseweb="tab"] { color:#5b6e80 !important; font-weight:700 !important; padding-left:15px !important; padding-right:15px !important; }
button[data-baseweb="tab"][aria-selected="true"] { color:var(--rose) !important; }
button[data-baseweb="tab"] p { font-size:.9rem !important; }
[data-baseweb="tab-list"] { gap:4px; border-bottom:1px solid var(--line); }

.case-brief { display:grid; grid-template-columns:1.25fr .75fr; gap:18px; margin-top:18px; }
.summary-box,.handoff-box { background:#fff; border:1px solid var(--line); border-radius:22px; padding:22px; box-shadow:0 10px 30px rgba(10,29,49,.045); }
.handoff-item { padding:12px 0; border-bottom:1px solid #edf1f4; }
.handoff-item:last-child { border-bottom:0; }
.handoff-item strong { color:var(--navy-900); }
.handoff-item p { color:var(--muted); margin:4px 0 0; font-size:.84rem; line-height:1.5; }

.evidence-card { border:1px solid var(--line); background:#fff; border-radius:18px; padding:17px 18px; margin:11px 0; box-shadow:0 7px 23px rgba(10,29,49,.04); }
.evidence-top { display:flex; justify-content:space-between; gap:14px; align-items:flex-start; }
.evidence-title { font-weight:800; color:var(--ink); }
.confidence { padding:5px 9px; border-radius:999px; background:#eef4f8; color:#4f6678; font-size:.69rem; font-weight:800; text-transform:uppercase; }
.source-line { color:var(--muted); font-size:.75rem; margin-top:5px; }
.quote { margin-top:10px; border-left:3px solid var(--rose-2); padding:9px 12px; background:#fff7fa; color:#536477; border-radius:0 12px 12px 0; font-style:italic; }

.check-grid { display:grid; grid-template-columns:repeat(2,1fr); gap:11px; margin-top:14px; }
.check-card { border:1px solid var(--line); border-radius:17px; padding:15px; background:#fff; }
.check-card .check-top { display:flex; justify-content:space-between; gap:10px; align-items:center; }
.check-card strong { font-size:.9rem; }
.state { font-size:.68rem; font-weight:800; text-transform:uppercase; padding:5px 8px; border-radius:999px; }
.state.present { color:#12684c; background:#e7f7f1; }
.state.missing { color:#8b294a; background:#fff0f4; }
.state.unclear { color:#7c5200; background:#fff6dc; }
.state.not-applicable { color:#536477; background:#eef3f7; }
.check-evidence { color:var(--muted); font-size:.76rem; line-height:1.45; margin-top:8px; }

.gap-card { border:1px solid var(--line); border-radius:18px; background:#fff; padding:17px; margin:11px 0; }
.gap-title { display:flex; justify-content:space-between; align-items:center; gap:12px; }
.gap-status { color:#8b294a; background:#fff0f4; border-radius:999px; padding:5px 8px; text-transform:uppercase; font-size:.66rem; font-weight:800; }
.question { margin-top:10px; padding:11px 13px; border-radius:13px; background:#f1f6fa; color:#37556e; font-size:.84rem; }

.capability-path { display:grid; grid-template-columns:1fr 1.15fr 1fr; gap:13px; margin:16px 0; }
.cap-node { border:1px solid var(--line); background:#fff; border-radius:19px; padding:18px; }
.cap-node.middle { background:linear-gradient(145deg,#fff5f8,#f3f9fb); border-color:#e8c9d5; }
.cap-node small { color:var(--rose); text-transform:uppercase; font-weight:800; letter-spacing:.12em; }
.cap-node strong { display:block; margin:8px 0 5px; }
.cap-node p { color:var(--muted); font-size:.8rem; line-height:1.5; margin:0; }
.chip { display:inline-block; padding:7px 10px; margin:4px 5px 4px 0; border-radius:999px; background:#eef3f7; color:#36536c; font-size:.75rem; font-weight:600; }
.chip.ok { background:#e7f7f1; color:#12684c; }
.chip.warn { background:#fff2e5; color:#875100; }

.centre { background:#fff; border:1px solid var(--line); border-radius:21px; padding:19px; margin:12px 0; box-shadow:0 8px 25px rgba(10,29,49,.04); }
.centre-head { display:flex; justify-content:space-between; gap:16px; }
.centre h3 { margin:.1rem 0 .25rem; font-size:1.12rem; }
.score-ring { flex:0 0 68px; width:68px; height:68px; border-radius:50%; display:grid; place-items:center; color:white; font-family:'Manrope'; font-weight:800; background:conic-gradient(var(--rose) 0 75%,#dce6ed 75% 100%); box-shadow:inset 0 0 0 7px white,0 8px 20px rgba(10,29,49,.1); }
.centre-note { color:var(--muted); font-size:.78rem; line-height:1.55; }

.alert-red { border:1px solid #efcad6; background:#fff3f6; color:#713248; border-radius:16px; padding:14px 16px; margin:10px 0; }
.safety-footer { border:1px solid #dce5ec; background:#f4f8fb; border-radius:17px; padding:16px; color:#4c6275; line-height:1.55; }

/* Intro */
.intro-shell { min-height:82vh; display:grid; place-items:center; padding:25px 0; }
.intro-card { position:relative; overflow:hidden; width:min(1180px,96vw); border-radius:34px; color:white; background:linear-gradient(125deg,#071522 0%,#102f49 52%,#762447 100%); box-shadow:0 35px 110px rgba(7,20,34,.32); padding:56px; }
.intro-card:before { content:""; position:absolute; inset:0; background:radial-gradient(circle at 80% 28%,rgba(93,215,226,.25),transparent 21%),radial-gradient(circle at 88% 72%,rgba(240,103,154,.35),transparent 24%); }
.intro-copy { position:relative; z-index:2; width:58%; }
.intro-kicker { color:#8ee5ee; text-transform:uppercase; letter-spacing:.19em; font-weight:800; font-size:.73rem; }
.intro-card h1 { color:white; font-size:4rem; margin:.4rem 0 .7rem; }
.intro-card p { color:#e8f1f5; line-height:1.7; font-size:1.05rem; }
.intro-features { display:grid; grid-template-columns:repeat(2,1fr); gap:10px; margin-top:24px; }
.intro-feature { border:1px solid rgba(255,255,255,.16); background:rgba(255,255,255,.07); border-radius:14px; padding:12px 13px; font-size:.8rem; color:#eaf4f7; }
.intro-orbit { position:absolute; right:8%; top:14%; width:340px; height:340px; z-index:2; }
.orbit { position:absolute; inset:0; border:1px solid rgba(255,255,255,.18); border-radius:50%; animation:spin 18s linear infinite; }
.orbit.o2 { inset:45px; animation-direction:reverse; animation-duration:13s; }
.orbit.o3 { inset:90px; animation-duration:9s; }
.orbit:before { content:""; position:absolute; width:14px; height:14px; border-radius:50%; background:#63d8e3; top:18px; left:50%; box-shadow:0 0 24px #63d8e3; }
.orbit.o2:before { background:#f06b9c; box-shadow:0 0 24px #f06b9c; }
.orbit-center { position:absolute; inset:128px; display:grid; place-items:center; border-radius:27px; background:linear-gradient(145deg,#2d718c,#c34776); box-shadow:0 0 0 12px rgba(255,255,255,.06),0 18px 45px rgba(0,0,0,.25); font-size:2rem; animation:pulse 2.2s ease-in-out infinite; }
.scan-line { position:absolute; right:4%; bottom:15%; width:420px; height:2px; background:linear-gradient(90deg,transparent,#6de7ee,#f579a7,transparent); animation:scan 3.3s ease-in-out infinite; }
@keyframes spin { to { transform:rotate(360deg); } }
@keyframes pulse { 50% { transform:scale(1.06); box-shadow:0 0 0 20px rgba(255,255,255,.035),0 18px 45px rgba(0,0,0,.25); } }
@keyframes scan { 0%,100% { transform:translateY(-95px); opacity:.25; } 50% { transform:translateY(95px); opacity:1; } }

@media(max-width:950px){
  .workflow,.metrics { grid-template-columns:repeat(2,1fr); }
  .case-brief,.capability-path { grid-template-columns:1fr; }
  .intro-copy { width:100%; }
  .intro-orbit,.scan-line { opacity:.22; }
  .intro-card { padding:35px; }
  .intro-card h1 { font-size:2.7rem; }
}
@media(max-width:620px){
  .workflow,.metrics,.ingest-summary,.check-grid,.intro-features { grid-template-columns:1fr; }
  .hero { padding:28px 24px; }
  .hero h1 { font-size:2.35rem; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def esc(value) -> str:
    return html.escape(str(value or ""))


@dataclass
class _MemoryUpload:
    name: str
    payload: bytes

    def getvalue(self) -> bytes:
        return self.payload


@st.cache_data(show_spinner=False)
def _parse_cached(items: tuple[tuple[str, bytes], ...]) -> ParseBundle:
    uploads = [_MemoryUpload(name, payload) for name, payload in items]
    return parse_uploaded_files(uploads)


def _render_intro() -> None:
    st.markdown(
        """
        <style>[data-testid="stSidebar"]{display:none;} .block-container{max-width:1500px;padding-top:1rem;}</style>
        <div class="intro-shell">
          <section class="intro-card">
            <div class="intro-copy">
              <div class="intro-kicker">AMD-validated breast cancer care navigation</div>
              <h1>SenoNav AI</h1>
              <p>From fragmented medical records to a traceable, referral-ready care pathway. SenoNav organises evidence, identifies missing information, maps care capabilities, and prepares a professional Care Passport for human review.</p>
              <div class="intro-features">
                <div class="intro-feature">✦ Scanned PDF and document-vision intake</div>
                <div class="intro-feature">✦ Page-linked clinical evidence ledger</div>
                <div class="intro-feature">✦ Weighted referral-readiness checklist</div>
                <div class="intro-feature">✦ Explainable capability matching</div>
              </div>
            </div>
            <div class="intro-orbit">
              <div class="orbit"></div><div class="orbit o2"></div><div class="orbit o3"></div>
              <div class="orbit-center">✦</div>
            </div>
            <div class="scan-line"></div>
          </section>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, middle, _ = st.columns([1.25, 1, 1.25])
    with middle:
        if st.button("Enter care navigation workspace", use_container_width=True, type="primary"):
            st.session_state["workspace_entered"] = True
            st.rerun()
    st.caption("Privacy-first prototype · Human clinical review required · Navigation, not diagnosis")


if not st.session_state.get("workspace_entered", False):
    _render_intro()
    st.stop()


with st.sidebar:
    st.markdown(
        """
        <div class="seno-brand">
          <div class="brand-mark">✦</div>
          <div><div class="brand-name">SenoNav AI</div><div class="brand-sub">Care navigation workspace</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("---")
    st.markdown("#### Case context")
    patient_name = st.text_input("Case reference", placeholder="Optional reference name")
    country = st.selectbox("Current country", ["Bangladesh", "India", "United Kingdom", "United States", "Other"])
    language = st.selectbox("Preferred language", ["English", "Bangla", "Hindi", "Assamese", "Tamil", "Marathi"])
    goal = st.selectbox(
        "Navigation goal",
        ["Second-opinion preparation", "Referral preparation", "Understand my reports", "Find suitable care capabilities"],
    )
    destination = st.selectbox("Preferred destination", ["India", "Bangladesh", "No preference", "Other"])
    st.markdown("---")
    st.markdown("#### Privacy boundary")
    st.caption("Use de-identified records. Remove names, IDs, phone numbers, addresses, barcodes, and account numbers before upload.")
    if st.button("Return to welcome screen", use_container_width=True):
        st.session_state["workspace_entered"] = False
        st.rerun()


st.markdown(
    """
    <div class="topbar">
      <div class="product-lockup"><div class="mini-mark">✦</div><div><strong>SenoNav clinical navigation</strong><div class="muted" style="font-size:.76rem">Evidence-led referral preparation</div></div></div>
      <div class="secure-pill"><span class="secure-dot"></span> Session-only document processing</div>
    </div>
    <section class="hero">
      <div class="hero-content">
        <div class="hero-kicker">Breast cancer care navigation</div>
        <h1>Build a safer path to the next care team</h1>
        <p>SenoNav transforms complex medical records into a source-linked case brief, a weighted referral-readiness checklist, a care capability profile, and a downloadable handoff package for qualified human review.</p>
        <div class="hero-meta">
          <span class="hero-chip">Document vision</span>
          <span class="hero-chip">Evidence ledger</span>
          <span class="hero-chip">Referral readiness</span>
          <span class="hero-chip">Capability matching</span>
          <span class="hero-chip">Care Passport</span>
        </div>
      </div>
    </section>
    <div class="workflow">
      <div class="workflow-step"><div class="num">STEP 01</div><strong>Assemble records</strong><span>PDF, image, or text</span></div>
      <div class="workflow-step"><div class="num">STEP 02</div><strong>Ground the evidence</strong><span>Source and page linked</span></div>
      <div class="workflow-step"><div class="num">STEP 03</div><strong>Assess readiness</strong><span>Weighted document checklist</span></div>
      <div class="workflow-step"><div class="num">STEP 04</div><strong>Prepare handoff</strong><span>Capabilities and passport</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

left, right = st.columns([1.1, .9], gap="large")
with left:
    st.markdown(
        """
        <div class="med-panel">
          <div class="eyebrow">Document intake</div>
          <h2>Assemble the case record</h2>
          <p class="muted">Upload readable PDFs, scanned PDFs, images, or text reports. Image-only pages are rendered for document vision while digital text is preserved with page markers.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    uploads = st.file_uploader(
        "Upload medical records",
        type=["pdf", "txt", "md", "png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )
    use_sample = st.toggle("Use guided sample case", value=not bool(uploads), disabled=bool(uploads))
    privacy_confirmed = True
    if uploads:
        privacy_confirmed = st.checkbox(
            "I confirm these files are de-identified and suitable for this prototype.", value=False
        )

with right:
    st.markdown(
        """
        <div class="med-panel soft">
          <div class="eyebrow">Clinical boundary</div>
          <h2>Navigation, not diagnosis</h2>
          <p class="muted">SenoNav organises what records state, detects missing or unresolved referral information, and identifies service capabilities for human review.</p>
          <div class="boundary-card"><strong>Safety rule</strong><br>SenoNav does not prescribe treatment, estimate prognosis, interpret raw ultrasound or pathology images, or rank a doctor or hospital as “best.”</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

sample_path = Path(__file__).parent / "data" / "sample_report.txt"
bundle: ParseBundle | None = None
parse_error: str | None = None

try:
    if uploads:
        item_tuple = tuple((item.name, item.getvalue()) for item in uploads)
        bundle = _parse_cached(item_tuple)
    elif use_sample:
        sample_text = sample_path.read_text(encoding="utf-8")
        sample_doc = ParsedDocument(
            name="guided_sample_case.txt",
            text=f"--- Document: guided_sample_case.txt | Page 1 ---\n{sample_text}",
            pages=1,
            text_pages=1,
            vision_pages=0,
            page_modes=["text"],
        )
        bundle = ParseBundle(text=sample_doc.text, documents=[sample_doc], vision_pages=[])
except Exception as exc:
    parse_error = str(exc)

if parse_error:
    st.error(parse_error)

if bundle:
    st.markdown(
        f"""
        <div class="ingest-summary">
          <div class="ingest-cell"><strong>{len(bundle.documents)}</strong><span>documents</span></div>
          <div class="ingest-cell"><strong>{bundle.total_pages}</strong><span>pages</span></div>
          <div class="ingest-cell"><strong>{bundle.text_page_count}</strong><span>digital-text pages</span></div>
          <div class="ingest-cell"><strong>{bundle.vision_page_count}</strong><span>vision-prepared pages</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if bundle.vision_page_count:
        st.markdown(
            f'<div class="vision-note"><strong>Document vision prepared:</strong> {bundle.vision_page_count} scanned or image-only page(s) will be sent to the configured vision-capable model with their document and page references.</div>',
            unsafe_allow_html=True,
        )
    with st.expander("Review extracted document text", expanded=False):
        st.text_area("Extracted document content", bundle.text, height=280, label_visibility="collapsed")

can_run = bool(bundle and bundle.text and privacy_confirmed)
run = st.button(
    "Generate SenoNav Care Map",
    type="primary",
    use_container_width=True,
    disabled=not can_run,
)

if uploads and not privacy_confirmed:
    st.info("Confirm de-identification before generating the Care Map.", icon="🔒")

if run and bundle:
    context = {
        "name": patient_name,
        "country": country,
        "language": language,
        "goal": goal,
        "destination": destination,
    }
    progress = st.progress(0, text="Preparing the document evidence layer…")
    with st.spinner("Building an evidence-grounded care navigation record…"):
        progress.progress(25, text="Reading document text and scanned pages…")
        analysis, meta = analyze_report(bundle.text, context, bundle.vision_pages)
        progress.progress(65, text="Validating referral readiness and safety boundaries…")
        readiness = calculate_readiness(analysis)
        matches = match_hospitals(
            analysis.get("hospital_requirements", []),
            None if destination == "No preference" else destination,
        )
        progress.progress(100, text="Care Map ready")
    progress.empty()
    st.session_state.update(
        {
            "analysis": analysis,
            "meta": meta,
            "matches": matches,
            "patient": context,
            "readiness": readiness,
            "document_stats": {
                "documents": len(bundle.documents),
                "pages": bundle.total_pages,
                "text_pages": bundle.text_page_count,
                "vision_pages": bundle.vision_page_count,
            },
        }
    )

analysis = st.session_state.get("analysis")
if analysis:
    meta = st.session_state["meta"]
    matches = st.session_state["matches"]
    patient = st.session_state["patient"]
    readiness = st.session_state["readiness"]
    stats = st.session_state["document_stats"]
    findings = analysis.get("confirmed_findings", [])
    gaps = analysis.get("missing_or_unclear_information", [])

    st.markdown(
        f"""
        <div class="result-head">
          <div><div class="eyebrow">Generated care navigation record</div><h2>Patient Care Map</h2></div>
          <div class="status-row">
            <span class="{'status-live' if meta.get('mode') == 'live' else 'status-safe'}">{'● Live reasoning enabled' if meta.get('mode') == 'live' else '● Safety review mode'}</span>
            <span class="priority">Priority: {esc(analysis.get('navigation_priority', 'prompt human follow-up'))}</span>
          </div>
        </div>
        <div class="metrics">
          <div class="metric"><div class="metric-top"><div class="metric-value">{readiness['score']}%</div><div class="metric-icon">R</div></div><div class="metric-label">Referral-document readiness<br>Weighted completeness only</div></div>
          <div class="metric"><div class="metric-top"><div class="metric-value">{len(findings)}</div><div class="metric-icon">E</div></div><div class="metric-label">Evidence-linked findings<br>Traceable to document and page</div></div>
          <div class="metric"><div class="metric-top"><div class="metric-value">{readiness['open_items']}</div><div class="metric-icon">!</div></div><div class="metric-label">Open readiness items<br>Missing or unresolved</div></div>
          <div class="metric"><div class="metric-top"><div class="metric-value">{stats['documents']}/{stats['pages']}</div><div class="metric-icon">D</div></div><div class="metric-label">Documents / pages processed<br>{stats['vision_pages']} vision-prepared</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tabs = st.tabs(
        ["Case brief", "Evidence ledger", "Readiness & gaps", "Care network", "Matched centres", "Care Passport"]
    )

    with tabs[0]:
        st.markdown('<div class="case-brief">', unsafe_allow_html=True)
        c1, c2 = st.columns([1.2, .8], gap="large")
        with c1:
            st.markdown('<div class="summary-box"><div class="eyebrow">Plain-language case brief</div>', unsafe_allow_html=True)
            st.write(analysis.get("plain_language_summary", ""))
            st.markdown("</div>", unsafe_allow_html=True)
            st.markdown("### Navigation actions")
            for index, step in enumerate(analysis.get("next_steps", []), start=1):
                st.markdown(f"**{index:02d}.** {step}")
            red_flags = analysis.get("red_flags_for_human_review", [])
            if red_flags:
                st.markdown("### Escalate for human review")
                for flag in red_flags:
                    st.markdown(f'<div class="alert-red">{esc(flag)}</div>', unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="handoff-box"><div class="eyebrow">Human handoff</div><h3>Care-team categories</h3>', unsafe_allow_html=True)
            for item in analysis.get("recommended_specialists", []):
                st.markdown(
                    f'<div class="handoff-item"><strong>{esc(item.get("specialist"))}</strong><p>{esc(item.get("reason"))}</p></div>',
                    unsafe_allow_html=True,
                )
            st.markdown("</div>", unsafe_allow_html=True)
            st.markdown("### Questions to bring")
            for question in analysis.get("questions_for_the_doctor", []):
                st.markdown(f"☐ {question}")
        st.markdown("</div>", unsafe_allow_html=True)

    with tabs[1]:
        st.markdown("### Evidence ledger")
        st.caption("Every confirmed finding must remain traceable to the supplied document and page.")
        if not findings:
            st.warning("No evidence-linked findings were produced. Review scan quality, model vision support, or extracted text.")
        for item in findings:
            st.markdown(
                f"""
                <div class="evidence-card">
                  <div class="evidence-top"><div class="evidence-title">{esc(item.get('finding'))}</div><div class="confidence">{esc(item.get('confidence'))}</div></div>
                  <div class="source-line">{esc(item.get('document'))} · Page {esc(item.get('page'))} · {esc(item.get('category'))} · {esc(item.get('evidence_type'))} evidence</div>
                  <div class="quote">“{esc(item.get('source_quote'))}”</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tabs[2]:
        st.markdown("### Weighted referral-readiness checklist")
        st.caption("The score measures document completeness—not cancer severity, treatment readiness, or prognosis.")
        st.markdown('<div class="check-grid">', unsafe_allow_html=True)
        for row in readiness["rows"]:
            css_state = row["status"].replace(" ", "-")
            st.markdown(
                f"""
                <div class="check-card">
                  <div class="check-top"><strong>{esc(row['label'])}</strong><span class="state {css_state}">{esc(row['status'])}</span></div>
                  <div class="check-evidence">{esc(row['evidence'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("### Open referral questions")
        for item in gaps:
            st.markdown(
                f"""
                <div class="gap-card">
                  <div class="gap-title"><strong>{esc(item.get('item'))}</strong><span class="gap-status">{esc(item.get('status'))}</span></div>
                  <p class="muted">{esc(item.get('why_it_matters'))}</p>
                  <div class="question">Question: {esc(item.get('next_question'))}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tabs[3]:
        requirements = analysis.get("hospital_requirements", [])
        st.markdown("### Care Capability Graph")
        st.markdown(
            """
            <div class="capability-path">
              <div class="cap-node"><small>Input layer</small><strong>Medical record package</strong><p>Pathology, biomarkers, imaging, medications, and referral context.</p></div>
              <div class="cap-node middle"><small>SenoNav evidence engine</small><strong>Evidence + readiness synthesis</strong><p>Direct findings, unresolved items, weighted checklist, and safety validation.</p></div>
              <div class="cap-node"><small>Human handoff</small><strong>Care capability profile</strong><p>Services a navigator or clinician should confirm before referral.</p></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("#### Capabilities to confirm")
        st.markdown("".join(f'<span class="chip">{esc(item)}</span>' for item in requirements), unsafe_allow_html=True)
        limitations = analysis.get("confidence_and_limitations", [])
        if limitations:
            st.markdown("#### Confidence and limitations")
            for limitation in limitations:
                st.markdown(f"- {limitation}")

    with tabs[4]:
        st.markdown("### Explainable centre matching")
        st.caption("Coverage scores describe listed service capabilities only. They are not quality, outcome, cost, or 'best hospital' rankings.")
        for hospital in matches:
            matched = "".join(f'<span class="chip ok">{esc(item)}</span>' for item in hospital["matched"])
            missing = "".join(f'<span class="chip warn">Not verified: {esc(item)}</span>' for item in hospital["missing"])
            st.markdown(
                f"""
                <div class="centre">
                  <div class="centre-head">
                    <div><div class="eyebrow">{esc(hospital['type'])}</div><h3>{esc(hospital['name'])}</h3><div class="muted" style="font-size:.79rem">{esc(hospital['city'])}, {esc(hospital['country'])}</div></div>
                    <div class="score-ring">{hospital['match_score']}%</div>
                  </div>
                  <p>{matched}</p><p>{missing}</p>
                  <p class="centre-note">{esc(hospital['explanation'])}<br><strong>{esc(hospital['verification_status'])}</strong> · Last checked {esc(hospital['last_verified'])}<br>{esc(hospital['source_note'])}</p>
                  <a href="{esc(hospital['source_url'])}" target="_blank">Open official institutional source ↗</a>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tabs[5]:
        st.markdown("### Export the Care Passport")
        st.write(
            "Generate a professional handoff PDF containing the case brief, evidence ledger, weighted readiness checklist, open questions, care-team categories, and top capability-matched centres."
        )
        analysis_for_pdf = {**analysis, "readiness_score": readiness["score"]}
        passport = generate_care_passport(patient, analysis_for_pdf, matches, readiness, stats)
        st.download_button(
            "Download SenoNav Care Passport",
            data=passport,
            file_name="senonav-care-passport.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
        st.markdown(
            f'<div class="safety-footer"><strong>Clinical safety notice</strong><br>{esc(analysis.get("safety_message"))}</div>',
            unsafe_allow_html=True,
        )
        with st.expander("Processing audit details"):
            st.write(
                {
                    "reasoning_mode": meta.get("mode"),
                    "vision_pages": meta.get("vision_pages", 0),
                    "documents": stats["documents"],
                    "pages": stats["pages"],
                    "readiness_score": readiness["score"],
                }
            )
            if meta.get("mode") != "live":
                st.code(meta.get("error", "A live endpoint was not available."))
else:
    st.info("Add records or keep the guided sample case enabled, then generate the Care Map.", icon="🧭")

st.markdown("---")
st.caption(
    "SenoNav AI · Evidence-linked referral preparation · Use de-identified records · Institutional service capabilities must be reconfirmed directly before any real-world referral."
)
