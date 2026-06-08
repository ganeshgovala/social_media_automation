import streamlit as st
import datetime
import urllib.parse
import html
import re
from sqlalchemy.orm import Session
from src.database.db import SessionLocal
from src.database.models import Post, Account, PostStatus
from src.publisher.linkedin_auth import get_authorization_url, exchange_code_for_token, fetch_linkedin_profile, LINKEDIN_CLIENT_ID
from src.publisher.linkedin import LinkedInPublisher
from src.trends.fetcher import get_combined_trends
from src.ai.generator import evaluate_trend_relevance, generate_linkedin_post

st.set_page_config(
    page_title="Social Media Automation",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={"About": "AI-powered Social Media Content Automation Platform"}
)

# ---------------------------------------------------------------------------
# Design system — "Warm Editorial Fintech" (Orbix-inspired)
# Coral accent on warm light-gray, soft rounded white cards, dark pill nav.
# ---------------------------------------------------------------------------
def inject_custom_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,600;12..96,700;12..96,800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {
            --bg:        #f2f2f2;
            --surface:   #ffffff;
            --surface-2: #faf9f7;
            --ink:       #18120f;
            --ink-2:     #4b4540;
            --muted:     #908a83;
            --line:      #ece8e2;
            --accent:    #0059e8;
            --accent-2:  #3b82f6;
            --accent-soft:#e7f0ff;
            --green:     #2f9e6f;
            --green-soft:#e4f5ec;
            --amber:     #e2940f;
            --amber-soft:#fbefd6;
            --red:       #e0492f;
            --red-soft:  #fbe5e0;
            --radius:    22px;
            --radius-sm: 14px;
            --shadow-sm: 0 1px 2px rgba(24,18,15,.04);
            --shadow:    0 14px 38px -18px rgba(24,18,15,.22);
            --shadow-accent: 0 12px 26px -12px rgba(0,89,232,.45);
        }

        * { font-family: 'Plus Jakarta Sans', -apple-system, sans-serif; }

        html, body, [data-testid="stAppViewContainer"] {
            background-color: var(--bg) !important;
            color: var(--ink) !important;
        }

        /* Pull content up; the old top chrome is hidden */
        [data-testid="stHeader"] { background: transparent !important; height: 0; }
        [data-testid="stMainBlockContainer"], .block-container {
            padding-top: 1rem !important;
            padding-bottom: 3rem !important;
            max-width: 1320px;
        }

        h1, h2, h3, .display {
            font-family: 'Bricolage Grotesque', sans-serif !important;
            letter-spacing: -0.02em;
            color: var(--ink);
        }

        /* ---------------- Sidebar ---------------- */
        /* Always-visible, fixed sidebar — no collapse toggle */
        [data-testid="stSidebar"] {
            background-color: var(--surface) !important;
            border-right: 1px solid var(--line);
            transform: none !important;
            visibility: visible !important;
            margin-left: 0 !important;
            min-width: 300px !important;
            width: 300px !important;
            align-items: start !important;
        }
        [data-testid="stSidebar"][aria-expanded="false"] {
            transform: none !important;
            margin-left: 0 !important;
            visibility: visible !important;
        }
        [data-testid="stSidebar"] > div { padding-top: .4rem; }

        /* Collapse the empty sidebar header bar to reclaim top space */
        [data-testid="stSidebarHeader"] {
            padding: 0 !important; height: 0 !important; min-height: 0 !important;
        }
        /* Hide Streamlit's auto-generated multipage nav (Privacy Policy, Terms,
           Data Deletion). These are reachable via the footer links instead. */
        [data-testid="stSidebarNav"] { display: none !important; }
        /* Hide every flavour of the collapse / re-open toggle button */
        [data-testid="stSidebarCollapseButton"],
        [data-testid="stExpandSidebarButton"],
        [data-testid="stSidebarHeader"] button,
        button[kind="headerNoPadding"] {
            display: none !important;
        }

        .brand {
            display: flex; align-items: center; gap: .7rem;
            padding: 0 .3rem 1.4rem .3rem;
            margin-bottom: .6rem;
            border-bottom: 1px solid var(--line);
        }
        .brand-mark {
            width: 42px; height: 42px; border-radius: 13px; flex: none;
            background: linear-gradient(140deg, var(--ink) 0%, #34281f 100%);
            display: flex; align-items: center; justify-content: center;
            color: var(--accent-2); font-size: 1.25rem;
            box-shadow: var(--shadow);
        }
        .brand-name {
            font-family:'Bricolage Grotesque',sans-serif;
            font-weight: 800; font-size: 1.12rem; color: var(--ink); line-height: 1.05;
        }
        .brand-sub { font-size: .76rem; color: var(--muted); font-weight: 600; }

        .nav-label {
            font-size: .7rem; font-weight: 800; letter-spacing: .14em;
            color: var(--muted); text-transform: uppercase;
            margin: 1.2rem .4rem .5rem .4rem;
        }

        /* Radio -> pill navigation */
        [data-testid="stSidebar"] [role="radiogroup"] { gap: .28rem; }
        [data-testid="stSidebar"] [role="radiogroup"] label {
            display: flex; align-items: center; gap: .65rem;
            padding: .7rem 1rem !important; margin: 0;
            border-radius: 999px; cursor: pointer;
            color: var(--ink-2); font-weight: 600; font-size: .95rem;
            transition: all .18s ease;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display: none !important; }
        [data-testid="stSidebar"] [role="radiogroup"] label:hover {
            background: var(--surface-2); color: var(--ink);
        }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
            background: var(--ink); color: #fff !important; box-shadow: var(--shadow);
        }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color:#fff !important; }
        [data-testid="stSidebar"] [role="radiogroup"] label p {
            font-size: .95rem !important; font-weight: 600 !important; margin: 0 !important;
        }

        .help-card {
            margin-top: 1.6rem; padding: 1.1rem 1.1rem 1.2rem;
            border-radius: var(--radius);
            background: linear-gradient(155deg, var(--ink) 0%, #2c2118 100%);
            color: #fff; box-shadow: var(--shadow);
        }
        .help-card h4 { margin: 0 0 .35rem; font-size: 1rem; font-family:'Bricolage Grotesque',sans-serif; color:#fff;}
        .help-card p { margin: 0 0 .9rem; font-size: .82rem; color: #cdc6bf; line-height: 1.45; }
        .help-card .pill {
            display: inline-block; background: var(--accent); color: #fff;
            font-size: .78rem; font-weight: 700; padding: .5rem 1rem; border-radius: 999px;
        }

        /* ---------------- Page header ---------------- */
        .page-head { margin-bottom: 1rem; }
        .page-title {
            font-family: 'Bricolage Grotesque', sans-serif;
            font-size: 2rem; font-weight: 800; color: var(--ink);
            line-height: 1.02; margin: 0; letter-spacing: -.03em;
        }
        .crumb { display:flex; align-items:center; gap:.5rem; margin-top:.3rem; font-size:.85rem; color:var(--muted); font-weight:600;}
        .crumb .cur { color: var(--accent); }
        .date-pill {
            display:inline-flex; align-items:center; gap:.5rem;
            background: var(--surface); border:1px solid var(--line);
            padding:.6rem 1.1rem; border-radius:999px; font-weight:700;
            font-size:.9rem; color:var(--ink); box-shadow: var(--shadow-sm);
        }

        /* ---------------- Cards ---------------- */
        .metrics-section { margin-bottom: .5rem; }
        .metric-card, .content-card, .post-card {
            background: var(--surface);
            border: 1px solid var(--line);
            box-shadow: var(--shadow-sm);
        }
        .metric-card {
            border-radius: var(--radius);
            padding: 1.4rem 1.5rem;
            transition: transform .22s ease, box-shadow .22s ease;
            min-height: 138px;
        }
        .metric-card:hover { transform: translateY(-3px); box-shadow: var(--shadow); }
        .chip {
            width: 38px; height: 38px; border-radius: 12px;
            display: flex; align-items: center; justify-content: center;
            font-size: 1.05rem; margin-right: .7rem; flex: none;
        }
        .metric-label { font-size: .92rem; font-weight: 700; color: var(--ink); margin: 0; }
        .metric-subtitle { font-size: .78rem; color: var(--muted); margin: .1rem 0 0; font-weight: 500; }
        .metric-value {
            font-family: 'Bricolage Grotesque', sans-serif;
            font-size: 2.7rem; font-weight: 800; margin: .7rem 0 0; line-height: 1;
            letter-spacing: -.03em;
        }

        .content-card { border-radius: var(--radius); padding: 1.6rem 1.7rem; margin-bottom: 1.4rem; }
        .content-card-title {
            font-family:'Bricolage Grotesque',sans-serif;
            font-size: 1.2rem; font-weight: 700; color: var(--ink);
            margin: 0 0 1rem; padding-bottom: .85rem; border-bottom: 1px solid var(--line);
            display: flex; align-items: center; gap: .55rem;
        }

        .post-card {
            border-radius: var(--radius-sm); padding: 1.2rem 1.3rem; margin-bottom: 1rem;
            border-left: 4px solid var(--accent); transition: all .18s ease;
        }
        .post-card:hover { box-shadow: var(--shadow); transform: translateY(-1px); }
        .post-card.draft     { border-left-color: var(--amber); }
        .post-card.approved  { border-left-color: var(--accent); }
        .post-card.published { border-left-color: var(--green); }
        .post-card.failed    { border-left-color: var(--red); }
        .post-title { font-size: 1.05rem; font-weight: 700; color: var(--ink); margin: 0 0 .4rem; display:flex; align-items:center; gap:.45rem;}
        .post-meta { font-size: .83rem; color: var(--muted); margin: 0; display:flex; align-items:center; gap:.45rem; flex-wrap:wrap; font-weight:600;}
        .post-content {
            font-size: .92rem; color: var(--ink-2); margin: .75rem 0 0; line-height: 1.6;
            padding: .85rem 1rem; background: var(--surface-2); border-radius: var(--radius-sm);
            border: 1px solid var(--line);
        }

        .status-badge {
            display:inline-flex; align-items:center; gap:.3rem;
            padding:.28rem .8rem; border-radius:999px; font-size:.72rem; font-weight:800;
            text-transform:uppercase; letter-spacing:.06em;
        }
        .status-draft     { background: var(--amber-soft); color: var(--amber); }
        .status-approved  { background: var(--accent-soft); color: var(--accent); }
        .status-published { background: var(--green-soft); color: var(--green); }
        .status-failed    { background: var(--red-soft); color: var(--red); }

        /* ---------------- Buttons ---------------- */
        .stButton > button {
            background: var(--accent) !important; color: #fff !important;
            border: none !important; border-radius: 999px !important;
            padding: .62rem 1.5rem !important; font-weight: 700 !important; font-size: .92rem !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important; letter-spacing: .01em !important;
            width: 100% !important; box-shadow: var(--shadow-accent) !important;
            transition: all .2s ease !important;
        }
        .stButton > button:hover { background: var(--accent-2) !important; transform: translateY(-2px); }
        .stButton > button:active { transform: translateY(0); }
        .stButton > button[kind="secondary"] {
            background: var(--surface) !important; color: var(--ink) !important;
            border: 1px solid var(--line) !important; box-shadow: var(--shadow-sm) !important;
        }
        .stButton > button[kind="secondary"]:hover { background: var(--surface-2) !important; }
        /* Link buttons (legal pages) — match the pill aesthetic */
        [data-testid="stLinkButton"] a {
            border-radius: 999px !important; border: 1px solid var(--line) !important;
            background: var(--surface) !important; color: var(--ink) !important;
            font-weight: 700 !important; box-shadow: var(--shadow-sm) !important;
        }
        [data-testid="stLinkButton"] a:hover {
            background: var(--surface-2) !important; border-color: var(--accent) !important;
            color: var(--accent) !important;
        }
        [data-testid="stFormSubmitButton"] > button {
            background: var(--accent) !important; color:#fff !important; border:none !important;
            border-radius: 999px !important; font-weight: 700 !important; box-shadow: var(--shadow-accent) !important;
        }

        /* ---------------- Tabs ---------------- */
        .stTabs [data-baseweb="tab-list"] { gap: .4rem; border-bottom: 1px solid var(--line); }
        .stTabs [data-baseweb="tab"] {
            background: transparent; border-radius: 999px; padding: .55rem 1.1rem;
            color: var(--muted); font-weight: 600; font-size: .9rem; border: none;
        }
        .stTabs [data-baseweb="tab"]:hover { color: var(--ink); background: var(--surface-2); }
        .stTabs [aria-selected="true"] { color: #fff !important; background: var(--ink) !important; }

        /* ---------------- Inputs ---------------- */
        .stTextArea label, .stTextInput label, .stDateInput label,
        .stTimeInput label, .stSelectbox label, .stRadio label {
            color: var(--ink) !important; font-weight: 700 !important; font-size: .9rem !important;
        }
        .stTextArea textarea, .stTextInput input, .stDateInput input,
        .stTimeInput input, .stSelectbox div[data-baseweb="select"] > div {
            border-radius: var(--radius-sm) !important; border: 1px solid var(--line) !important;
            background: var(--surface) !important; font-size: .92rem !important;
        }
        .stTextArea textarea:focus, .stTextInput input:focus {
            border-color: var(--accent) !important;
            box-shadow: 0 0 0 3px var(--accent-soft) !important;
        }

        /* Inline radio (Generate Content options) */
        [data-testid="stMainBlockContainer"] .stRadio > div {
            background: var(--surface-2); padding: .8rem 1rem; border-radius: var(--radius-sm);
            border: 1px solid var(--line);
        }

        /* ---------------- Alerts / expander / scrollbar ---------------- */
        .stAlert { border-radius: var(--radius-sm); border: none !important; }
        [data-testid="stExpander"] details {
            border: 1px solid var(--line) !important; border-radius: var(--radius-sm) !important;
            background: var(--surface) !important;
        }
        [data-testid="stExpander"] summary { font-weight: 700; color: var(--ink); }

        progress::-webkit-progress-value { background: var(--accent) !important; }
        [data-testid="stProgress"] > div > div > div > div { background: var(--accent) !important; }

        /* Card containers (drafts, platform cards) — force a white surface.
           Streamlit 1.58 exposes container keys as `st-key-<key>` classes. */
        [class*="st-key-card-"] {
            background: var(--surface) !important;
            border: 1px solid var(--line) !important;
            border-radius: var(--radius) !important;
            box-shadow: var(--shadow-sm) !important;
            margin-bottom: 1rem;
        }
        [class*="st-key-card-"]:hover { box-shadow: var(--shadow) !important; }

        /* Platform cards (Social Media Handles) */
        .platform-grid {
            display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
            gap: 1rem; margin-bottom: .6rem;
        }
        .platform-card {
            background: var(--surface); border: 1px solid var(--line);
            border-radius: var(--radius); padding: 1.4rem 1.45rem;
            transition: transform .2s ease, box-shadow .2s ease;
        }
        .platform-card:hover { transform: translateY(-3px); box-shadow: var(--shadow); }
        .platform-card.soon { opacity: .78; }
        .plat-logo {
            width: 46px; height: 46px; border-radius: 13px;
            display: flex; align-items: center; justify-content: center;
            font-weight: 800; font-size: 1.15rem; color: #fff; margin-bottom: .9rem;
            box-shadow: var(--shadow-sm);
        }
        .plat-name { font-family:'Bricolage Grotesque',sans-serif; font-weight: 700; font-size: 1.08rem; color: var(--ink); }
        .plat-sub { font-size: .8rem; color: var(--muted); margin: .15rem 0 1.1rem; font-weight: 500; line-height: 1.4; }
        .plat-connect {
            display: block; text-align: center; background: var(--ink); color: #fff !important;
            padding: .58rem; border-radius: 999px; font-weight: 700; font-size: .85rem;
            text-decoration: none !important; transition: background .2s ease;
        }
        .plat-connect:hover { background: #34281f; }
        .plat-soon {
            display: inline-block; background: var(--surface-2); color: var(--muted);
            padding: .42rem .95rem; border-radius: 999px; font-weight: 700; font-size: .78rem;
            border: 1px solid var(--line);
        }
        .plat-badge {
            display: inline-flex; align-items: center; gap: .3rem;
            background: var(--green-soft); color: var(--green);
            font-size: .7rem; font-weight: 800; padding: .28rem .7rem; border-radius: 999px;
        }
        .plat-user {
            display: flex; align-items: center; gap: .65rem; margin: .5rem 0 1rem;
            padding: .65rem .75rem; background: var(--surface-2);
            border: 1px solid var(--line); border-radius: var(--radius-sm);
        }
        .plat-avatar {
            width: 40px; height: 40px; border-radius: 50%; flex: none; color: #fff;
            display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 1.05rem;
        }
        .plat-user-name { font-weight: 700; color: var(--ink); font-size: .95rem; line-height: 1.15; }
        .plat-user-sub { font-size: .76rem; color: var(--muted); font-weight: 600; }

        /* Drafts — selectable list items */
        .draft-list-heading { font-weight: 700; color: var(--ink); font-size: 1rem; line-height: 1.25; margin: 0 0 .25rem; }
        .draft-list-snippet { font-size: .83rem; color: var(--muted); line-height: 1.45; }
        .draft-list-meta { font-size: .74rem; color: var(--muted); font-weight: 600; margin-top: .4rem; }

        /* Drafts — full styled post card */
        .score-badge {
            display: inline-block; background: var(--accent-soft); color: var(--accent);
            font-weight: 800; font-size: .74rem; padding: .3rem .8rem; border-radius: 999px;
            margin-bottom: .8rem; letter-spacing: .02em;
        }
        .draft-heading {
            font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.7rem; font-weight: 800;
            color: var(--ink); line-height: 1.15; letter-spacing: -.025em; margin: 0 0 1.1rem;
        }
        .draft-body { font-size: 1rem; color: var(--ink-2); line-height: 1.72; }
        .draft-body p { margin: 0 0 .9rem; }
        .draft-tags { display: flex; flex-wrap: wrap; gap: .5rem; margin-top: 1.2rem; }
        .draft-tag {
            background: var(--accent-soft); color: var(--accent); font-weight: 700;
            font-size: .82rem; padding: .38rem .85rem; border-radius: 999px;
        }

        /* Generate Content — step chips */
        .gen-step {
            flex: 1 1 0; min-width: 150px;
            background: var(--surface); border: 1px solid var(--line);
            border-radius: var(--radius-sm); padding: .7rem 1rem;
            font-weight: 700; font-size: .86rem; color: var(--ink-2);
            display: flex; align-items: center; gap: .55rem;
        }
        .gen-step b {
            display: inline-flex; align-items: center; justify-content: center;
            width: 22px; height: 22px; border-radius: 50%; flex: none;
            background: var(--accent-soft); color: var(--accent); font-size: .8rem;
        }

        /* Post details (history dialog) */
        .post-details {
            display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;
            margin-top: 1.2rem; padding-top: 1.1rem; border-top: 1px solid var(--line);
        }
        .pd-label { font-size: .72rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin-bottom: .2rem; }
        .pd-value { font-size: .95rem; font-weight: 600; color: var(--ink); }

        #MainMenu, footer, header { visibility: hidden; }
        
        /* Fixed sidebar - hide collapse button */
        [data-testid="stSidebar"] button[kind="header"] { display: none !important; }
        
        ::-webkit-scrollbar { width: 9px; height: 9px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #d8d2ca; border-radius: 6px; }
        ::-webkit-scrollbar-thumb:hover { background: var(--muted); }
        </style>
    """, unsafe_allow_html=True)

inject_custom_css()

# Dependancy Injection for DB
def get_db():
    db = SessionLocal()
    try:
        return db
    finally:
        db.close()

db = get_db()

# Helper function to get stats
def get_dashboard_stats():
    draft_count = db.query(Post).filter(Post.status == PostStatus.DRAFT.value).count()
    approved_count = db.query(Post).filter(Post.status == PostStatus.APPROVED.value).count()
    published_count = db.query(Post).filter(Post.status == PostStatus.PUBLISHED.value).count()
    failed_count = db.query(Post).filter(Post.status == PostStatus.FAILED.value).count()
    account_count = db.query(Account).count()
    return draft_count, approved_count, published_count, failed_count, account_count

def _looks_like_hashtags(text):
    tokens = text.split()
    if not tokens:
        return False
    hashed = [t for t in tokens if t.startswith("#")]
    return len(hashed) >= 1 and len(hashed) >= max(1, int(len(tokens) * 0.6))

def parse_post_content(content):
    """Split a generated post into score, catchy heading, body paragraphs, hashtags."""
    raw = (content or "").strip()

    # Strip the optional "[AI Relevance Score: X/10]" prefix added by the worker.
    score = None
    m = re.match(r"^\s*\[AI Relevance Score:\s*(\d+)\s*/\s*10\]\s*", raw)
    if m:
        score = m.group(1)
        raw = raw[m.end():].strip()

    # Prefer blank-line separated blocks; fall back to single lines.
    paras = [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]
    if len(paras) <= 1:
        lines = [l.strip() for l in raw.split("\n") if l.strip()]
        if lines:
            paras = lines

    heading, body, hashtags = "", [], ""
    if paras:
        heading = paras[0].strip("*# ").strip()
        rest = paras[1:]
        if rest and _looks_like_hashtags(rest[-1]):
            hashtags = rest[-1]
            body = rest[:-1]
        else:
            body = rest
    return {"score": score, "heading": heading, "body": body, "hashtags": hashtags}

# Navigate between pages programmatically (runs before the radio is re-created)
def go_to(page):
    st.session_state.nav = page

def generate_and_save_post(topic):
    """Generate a LinkedIn post for `topic`, save it as a draft, and offer a follow-up."""
    topic = (topic or "").strip()
    if not topic:
        st.warning("Please enter a topic first.")
        return

    existing = db.query(Post).filter(Post.topic == topic).first()
    if existing:
        st.warning(f"A draft for “{topic}” already exists — open the Drafts page to view it.")
        return

    with st.spinner(f"Writing a LinkedIn post about “{topic}”…"):
        try:
            content = generate_linkedin_post(topic)
        except Exception as e:
            st.error(f"Generation failed: {e}")
            return

    if not content:
        st.error("Couldn't generate content. Please try again.")
        return

    new_post = Post(topic=topic, content=content, status=PostStatus.DRAFT.value)
    db.add(new_post)
    db.commit()
    st.session_state.selected_draft = new_post.id
    st.success(f"✅ Draft created for “{topic}”.")
    st.button("Review in Drafts →", key="goto_drafts_after_gen", on_click=go_to, args=("Drafts",))

@st.dialog("Post details", width="large")
def show_post_dialog(post_id):
    """Modal showing a published post's full content plus metadata."""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        st.warning("This post no longer exists.")
        return

    parsed = parse_post_content(post.content)
    heading = parsed["heading"] or post.topic or "Untitled post"
    body_html = "".join(f"<p>{html.escape(p)}</p>" for p in parsed["body"])
    tags = re.findall(r"#[\w\d_]+", parsed["hashtags"])
    tags_html = "".join(f'<span class="draft-tag">{html.escape(t)}</span>' for t in tags)
    tags_block = f'<div class="draft-tags">{tags_html}</div>' if tags_html else ""

    st.markdown(
        f'<div class="draft-heading">{html.escape(heading)}</div>'
        + f'<div class="draft-body">{body_html}</div>'
        + tags_block,
        unsafe_allow_html=True,
    )

    when = post.published_time or post.created_at
    when_str = when.strftime('%b %d, %Y · %I:%M %p') if when else "—"
    is_published = post.status == PostStatus.PUBLISHED.value
    status_label = "✅ Published" if is_published else html.escape(post.status or "—")

    st.markdown(
        '<div class="post-details">'
        + f'<div><div class="pd-label">Platform</div><div class="pd-value">🔗 {html.escape(post.platform or "—")}</div></div>'
        + f'<div><div class="pd-label">Status</div><div class="pd-value">{status_label}</div></div>'
        + f'<div><div class="pd-label">Published</div><div class="pd-value">🕒 {when_str}</div></div>'
        + f'<div><div class="pd-label">Topic</div><div class="pd-value">{html.escape(post.topic or "—")}</div></div>'
        + '</div>',
        unsafe_allow_html=True,
    )

    if post.external_url:
        st.caption(f"LinkedIn reference: {post.external_url}")
    if post.error_message:
        st.error(f"Error: {post.error_message}")

# Sidebar navigation
with st.sidebar:
    st.markdown("""
        <div class="brand">
            <div class="brand-mark">◆</div>
            <div>
                <div class="brand-name">Chauwk</div>
                <div class="brand-sub">Social Media Automation</div>
            </div>
        </div>
        <div class="nav-label">Workspace</div>
    """, unsafe_allow_html=True)

    selection = st.radio("Go to", [
        "Dashboard",
        "Generate Content",
        "Drafts",
        "History",
        "Social Media Handles"
    ], label_visibility="collapsed", key="nav")

    # st.markdown("""
    #     <div class="help-card">
    #         <h4>Need a hand? 👋</h4>
    #         <p>Generate, schedule and publish AI-crafted posts in minutes.</p>
    #         <span class="pill">Quick start guide</span>
    #     </div>
    # """, unsafe_allow_html=True)

# Set section title
if selection == "Dashboard":
    section_title = "Dashboard"
elif selection == "Generate Content":
    section_title = "Generate Content"
elif selection == "Drafts":
    section_title = "Drafts"
elif selection == "History":
    section_title = "History"
elif selection == "Social Media Handles":
    section_title = "Social Media Handles"

# Page header
st.markdown(f"""
    <div class="page-head" style="display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:1rem;">
        <div>
            <h1 class="page-title">{section_title}</h1>
            <div class="crumb">
                <span>Home</span> <span>›</span> <span class="cur">{section_title}</span>
            </div>
        </div>
        <div class="date-pill">📅 {datetime.datetime.now().strftime("%a, %b %d %Y")}</div>
    </div>
""", unsafe_allow_html=True)

# Conditional rendering based on selection
if selection == "Dashboard":
    # Get stats
    draft_count, approved_count, published_count, failed_count, account_count = get_dashboard_stats()

    # Top metrics row with professional cards
    st.markdown('<div class="metrics-section">', unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div style="display: flex; align-items: center;">
                <div class="chip" style="background: var(--accent-soft); color: var(--accent);">📝</div>
                <div>
                    <div class="metric-label">Draft Posts</div>
                    <div class="metric-subtitle">Awaiting review</div>
                </div>
            </div>
            <div class="metric-value" style="color: var(--ink);">{draft_count}</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div style="display: flex; align-items: center;">
                <div class="chip" style="background: var(--accent-soft); color: var(--accent);">🔗</div>
                <div>
                    <div class="metric-label">Accounts</div>
                    <div class="metric-subtitle">Connected</div>
                </div>
            </div>
            <div class="metric-value" style="color: var(--ink);">{account_count}</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div style="display: flex; align-items: center;">
                <div class="chip" style="background: var(--green-soft); color: var(--green);">✅</div>
                <div>
                    <div class="metric-label">Published</div>
                    <div class="metric-subtitle">Total posts</div>
                </div>
            </div>
            <div class="metric-value" style="color: var(--ink);">{published_count}</div>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div style="display: flex; align-items: center;">
                <div class="chip" style="background: var(--red-soft); color: var(--red);">⚠️</div>
                <div>
                    <div class="metric-label">Failed</div>
                    <div class="metric-subtitle">Needs attention</div>
                </div>
            </div>
            <div class="metric-value" style="color: var(--ink);">{failed_count}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("")

    # Recent Drafts preview
    st.markdown("""
        <div style="margin: 1.2rem 0 1.1rem; display:flex; justify-content:space-between; align-items:flex-end;">
            <div>
                <h2 style="margin: 0 0 .25rem; font-size: 1.3rem; font-weight: 700; display:flex; align-items:center; gap:.5rem;">
                    📝 Recent Drafts
                </h2>
                <p style="margin: 0; color: var(--muted); font-size: .9rem; font-weight:500;">Your latest AI-generated posts awaiting review</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

    recent_drafts = db.query(Post).filter(Post.status == PostStatus.DRAFT.value).order_by(Post.created_at.desc()).limit(3).all()

    if not recent_drafts:
        st.info("No drafts yet — head to **Generate Content** to create your first AI-powered post.")
        st.button("✨ Generate Content", key="empty_to_gen", on_click=go_to, args=("Generate Content",))
    else:
        for p in recent_drafts:
            parsed = parse_post_content(p.content)
            heading = parsed["heading"] or p.topic or "Untitled draft"
            body_src = parsed["body"][0] if parsed["body"] else ""
            snippet = (body_src[:150] + "…") if len(body_src) > 150 else body_src
            created_short = p.created_at.strftime('%b %d, %Y')
            st.markdown(
                '<div class="post-card draft">'
                f'<div class="post-title">📝 {html.escape(heading)}</div>'
                f'<div class="post-meta">🕒 Created {created_short}</div>'
                f'<div class="post-content">{html.escape(snippet)}</div>'
                '</div>',
                unsafe_allow_html=True,
            )

        st.button("Manage all drafts →", key="dash_to_drafts", on_click=go_to, args=("Drafts",))

elif selection == "Generate Content":
    st.markdown(
        '<div style="margin-bottom:1rem; color:var(--muted); font-weight:500; max-width:760px;">'
        'Turn any topic into a polished, ready-to-post LinkedIn update. Choose how you want to start below — '
        'your post lands in <b>Drafts</b> for review.'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div style="display:flex; gap:.7rem; flex-wrap:wrap; margin-bottom:1.1rem;">'
        '<div class="gen-step"><b>1</b> Choose a topic</div>'
        '<div class="gen-step"><b>2</b> AI writes your post</div>'
        '<div class="gen-step"><b>3</b> Review &amp; publish in Drafts</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True, key="card-gen"):
        tab_custom, tab_trend = st.tabs(["✏️  Custom Topic", "🔥  Trending Topics"])

        # --- Custom topic ---
        with tab_custom:
            st.markdown("##### Write about your own topic")
            topic_input = st.text_input(
                "Your topic",
                placeholder="e.g., AI Voice Agents in Healthcare",
                key="custom_topic",
            )
            st.caption("Be specific — a focused topic produces a sharper, more relevant post.")
            if st.button("✨ Generate Post", type="primary", key="gen_custom"):
                generate_and_save_post(topic_input)

        # --- Trending topics ---
        with tab_trend:
            st.markdown("##### Pick from trending topics")
            fetch_col, hint_col = st.columns([1, 2], vertical_alignment="center")
            with fetch_col:
                if st.button("🔄 Fetch Trends", type="primary", key="fetch_trends_gen"):
                    with st.spinner("Fetching trending topics…"):
                        try:
                            st.session_state.fetched_trends = get_combined_trends() or []
                        except Exception as e:
                            st.session_state.fetched_trends = []
                            st.error(f"Error fetching trends: {e}")
            with hint_col:
                st.caption("Pulls current headlines from live news sources.")

            trends = st.session_state.get("fetched_trends")
            if trends:
                selected_trend = st.selectbox("Choose a trending topic", trends, key="trend_select_gen")
                if st.button("✨ Generate Post", type="primary", key="gen_trend"):
                    generate_and_save_post(selected_trend)
            elif trends == []:
                st.info("No trends found right now — try again, or use a custom topic.")

elif selection == "Drafts":
    drafts = db.query(Post).filter(Post.status == PostStatus.DRAFT.value).order_by(Post.created_at.desc()).all()

    count_label = f"{len(drafts)} draft{'s' if len(drafts) != 1 else ''}"
    st.markdown(f"""
        <div style="margin-bottom: 1.2rem; color: var(--muted); font-weight:500;">
            {count_label} awaiting review — pick one to read the full post, then edit, schedule, or remove it.
        </div>
    """, unsafe_allow_html=True)

    if not drafts:
        st.info("No drafts yet — head to **Generate Content** to create your first AI-powered post.")
        st.button("✨ Generate Content", key="drafts_to_gen", on_click=go_to, args=("Generate Content",))
    else:
        ids = [d.id for d in drafts]
        if st.session_state.get("selected_draft") not in ids:
            st.session_state.selected_draft = ids[0]

        list_col, detail_col = st.columns([1, 1.7], gap="large")

        # ---- Left: selectable draft list ----
        with list_col:
            for d in drafts:
                parsed = parse_post_content(d.content)
                heading = parsed["heading"] or d.topic or "Untitled draft"
                snippet_src = parsed["body"][0] if parsed["body"] else (parsed["heading"] or "")
                snippet = (snippet_src[:88] + "…") if len(snippet_src) > 88 else snippet_src
                is_sel = (d.id == st.session_state.selected_draft)
                created_short = d.created_at.strftime('%b %d, %Y')
                with st.container(border=True, key=f"card-draft-{d.id}"):
                    st.markdown(
                        f'<div class="draft-list-heading" style="margin: 0px 0px 14px 0px;">{html.escape(heading)}</div>'
                        f'<div class="draft-list-snippet" style="margin: 0px 0px 14px 0px;">{html.escape(snippet)}</div>'
                        f'<div class="draft-list-meta" style="margin: 0px 0px 14px 0px;">🕒 {created_short}</div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("● Viewing" if is_sel else "Open post", key=f"sel_{d.id}",
                                 type="primary" if is_sel else "secondary", use_container_width=True):
                        st.session_state.selected_draft = d.id
                        st.rerun()

        # ---- Right: full styled post card + actions ----
        with detail_col:
            current = db.query(Post).filter(Post.id == st.session_state.selected_draft).first() or drafts[0]
            parsed = parse_post_content(current.content)
            heading = parsed["heading"] or current.topic or "Untitled draft"
            body_html = "".join(f"<p>{html.escape(par)}</p>" for par in parsed["body"])
            tags = re.findall(r"#[\w\d_]+", parsed["hashtags"])
            tags_html = "".join(f'<span class="draft-tag">{html.escape(t)}</span>' for t in tags)
            score_html = f'<span class="score-badge">🎯 Relevance {parsed["score"]}/10</span>' if parsed["score"] else ""
            tags_block = f'<div class="draft-tags">{tags_html}</div>' if tags_html else ""
            created_str = current.created_at.strftime('%b %d, %Y at %I:%M %p')
            topic_str = html.escape(current.topic or "")

            # Build as a single flat HTML string (no indentation / blank lines) so
            # Streamlit's markdown parser renders it as HTML rather than a code block.
            card_html = (
                '<div style="padding:.4rem .3rem .2rem;">'
                + score_html
                + f'<div class="draft-heading">{html.escape(heading)}</div>'
                + f'<div class="draft-body">{body_html}</div>'
                + tags_block
                + f'<div class="draft-list-meta" style="margin-top:1.2rem;">📌 {topic_str} · Created {created_str}</div>'
                + '</div>'
            )

            with st.container(border=True, key="card-draftdetail"):
                st.markdown(card_html, unsafe_allow_html=True)

                st.markdown("<div style='height:.5rem;'></div>", unsafe_allow_html=True)
                post_col, edit_col, del_col = st.columns(3)

                with post_col:
                    with st.expander("🚀 Post Now"):
                        account = db.query(Account).filter(
                            Account.platform == "LinkedIn", Account.is_active == 1
                        ).first()
                        if not account:
                            st.warning("Connect a LinkedIn account first in **Social Media Handles**.")
                        else:
                            st.caption(f"Publishes publicly to LinkedIn as **{account.account_name}**.")
                            if st.button("Publish to LinkedIn", key=f"postnow_{current.id}"):
                                # Strip the internal relevance-score prefix before publishing.
                                post_text = re.sub(
                                    r"^\s*\[AI Relevance Score:\s*\d+\s*/\s*10\]\s*", "",
                                    current.content or "",
                                ).strip()
                                with st.spinner("Publishing to LinkedIn…"):
                                    publisher = LinkedInPublisher(account.access_token, account.platform_user_id)
                                    result = publisher.publish_text_post(post_text)
                                if result.get("success"):
                                    current.status = PostStatus.PUBLISHED.value
                                    current.published_time = datetime.datetime.utcnow()
                                    current.external_url = result.get("post_url")
                                    db.commit()
                                    st.session_state.selected_draft = None
                                    st.success("Published to LinkedIn! 🎉")
                                    st.rerun()
                                else:
                                    st.error(f"Failed to publish: {result.get('error')}")

                with edit_col:
                    with st.expander("✏️ Edit"):
                        new_topic = st.text_input("Topic", value=current.topic, key=f"edit_topic_{current.id}")
                        new_content = st.text_area("Content", value=current.content, height=240, key=f"edit_content_{current.id}")
                        if st.button("💾 Save changes", key=f"save_{current.id}"):
                            current.topic = new_topic
                            current.content = new_content
                            db.commit()
                            st.success("Draft updated.")
                            st.rerun()

                with del_col:
                    with st.expander("🗑️ Delete"):
                        st.caption("This permanently removes the draft.")
                        if st.button("Delete draft", key=f"del_{current.id}"):
                            db.delete(current)
                            db.commit()
                            st.session_state.selected_draft = None
                            st.rerun()

elif selection == "History":
    posted = db.query(Post).filter(
        Post.status == PostStatus.PUBLISHED.value
    ).order_by(Post.published_time.desc(), Post.created_at.desc()).all()

    count_label = f"{len(posted)} post{'s' if len(posted) != 1 else ''}"
    st.markdown(
        f'<div style="margin-bottom:1.2rem; color:var(--muted); font-weight:500;">'
        f'{count_label} published. Click any card to view the full content and details.'
        f'</div>',
        unsafe_allow_html=True,
    )

    if not posted:
        st.info("Nothing published yet — generate a draft and use **🚀 Post Now** to publish it.")
    else:
        for row_start in range(0, len(posted), 3):
            cols = st.columns(3, gap="medium")
            for col, p in zip(cols, posted[row_start:row_start + 3]):
                with col:
                    parsed = parse_post_content(p.content)
                    heading = parsed["heading"] or p.topic or "Untitled post"
                    snippet_src = parsed["body"][0] if parsed["body"] else (parsed["heading"] or "")
                    snippet = (snippet_src[:90] + "…") if len(snippet_src) > 90 else snippet_src
                    when = p.published_time or p.created_at
                    when_str = when.strftime('%b %d, %Y') if when else "—"
                    with st.container(border=True, key=f"card-hist-{p.id}"):
                        st.markdown(
                            f'<div class="draft-list-heading" style="margin:0 0 .5rem;">{html.escape(heading)}</div>'
                            f'<div class="draft-list-snippet">{html.escape(snippet)}</div>'
                            f'<div class="draft-list-meta">🔗 {html.escape(p.platform or "—")} · 🕒 {when_str}</div>',
                            unsafe_allow_html=True,
                        )
                        if st.button("View post", key=f"viewhist_{p.id}", use_container_width=True):
                            show_post_dialog(p.id)

elif selection == "Social Media Handles":
    st.markdown("""
        <div style="margin: .2rem 0 1.1rem;">
            <h2 style="margin:0 0 .25rem; font-size:1.3rem; font-weight:700;">🌐 Platforms</h2>
            <p style="margin:0; color:var(--muted); font-size:.9rem; font-weight:500;">Connect a network to start publishing. Connected accounts appear right on their card.</p>
        </div>
    """, unsafe_allow_html=True)

    accounts = db.query(Account).all()
    linkedin_accounts = [a for a in accounts if (a.platform or "").lower() == "linkedin"]
    linkedin_configured = bool(LINKEDIN_CLIENT_ID) and LINKEDIN_CLIENT_ID != "your_linkedin_client_id_here"
    linkedin_auth_url = get_authorization_url() if linkedin_configured else None

    platforms = [
        {"key": "linkedin",  "name": "LinkedIn",  "logo": "in", "bg": "#0A66C2", "sub": "Share professional posts & articles", "live": True},
        {"key": "x",         "name": "X",         "logo": "𝕏",  "bg": "#111111", "sub": "Post threads & short updates",        "live": False},
        {"key": "instagram", "name": "Instagram", "logo": "📸", "bg": "linear-gradient(135deg,#feda75,#d62976 45%,#962fbf 75%,#4f5bd5)", "sub": "Publish visual stories & reels", "live": False},
        {"key": "facebook",  "name": "Facebook",  "logo": "f",  "bg": "#1877F2", "sub": "Reach your page audience",            "live": False},
        {"key": "threads",   "name": "Threads",   "logo": "@",  "bg": "#111111", "sub": "Join the conversation",               "live": False},
    ]

    for row_start in range(0, len(platforms), 3):
        cols = st.columns(3)
        for col, plat in zip(cols, platforms[row_start:row_start + 3]):
            with col:
                with st.container(border=True, key=f"card-plat-{plat['key']}"):
                    is_linkedin = plat["key"] == "linkedin"
                    connected = is_linkedin and len(linkedin_accounts) > 0
                    badge = '<span class="plat-badge">● Connected</span>' if connected else ''

                    st.markdown(
                        '<div style="display:flex; align-items:flex-start; justify-content:space-between;">'
                        + f'<div class="plat-logo" style="background:{plat["bg"]};">{plat["logo"]}</div>'
                        + badge
                        + '</div>'
                        + f'<div class="plat-name">{plat["name"]}</div>',
                        unsafe_allow_html=True,
                    )

                    if connected:
                        # Show the connected user(s) right inside the same card.
                        for acc in linkedin_accounts:
                            initial = (acc.account_name or "?").strip()[:1].upper() or "?"
                            pic = getattr(acc, "profile_picture", None)
                            if pic:
                                avatar_html = (
                                    f'<img src="{html.escape(pic)}" alt="" '
                                    'style="width:40px;height:40px;border-radius:50%;object-fit:cover;flex:none;" />'
                                )
                            else:
                                avatar_html = f'<div class="plat-avatar" style="background:linear-gradient(135deg,{plat["bg"]},#3b8de0);">{initial}</div>'
                            st.markdown(
                                '<div class="plat-user">'
                                + avatar_html
                                + '<div>'
                                + f'<div class="plat-user-name">{html.escape(acc.account_name or "")}</div>'
                                + '<div class="plat-user-sub">Connected account</div>'
                                + '</div></div>',
                                unsafe_allow_html=True,
                            )
                            if st.button("Disconnect", key=f"disc_{acc.id}", type="secondary", use_container_width=True):
                                db.delete(acc)
                                db.commit()
                                st.rerun()
                    elif plat["live"]:
                        st.markdown(f'<div class="plat-sub">{plat["sub"]}</div>', unsafe_allow_html=True)
                        if linkedin_configured:
                            st.markdown(f'<a class="plat-connect" href="{linkedin_auth_url}" target="_blank">Connect</a>', unsafe_allow_html=True)
                        else:
                            st.markdown('<span class="plat-soon">⚙️ Configure .env</span>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div class="plat-sub">{plat["sub"]}</div>', unsafe_allow_html=True)
                        st.markdown('<span class="plat-soon">Coming soon</span>', unsafe_allow_html=True)

    st.markdown("")

    # Manual account entry
    with st.expander("🔧 Manual Account Entry (Developer Mode)", expanded=False):
        with st.form("add_account"):
            col1, col2 = st.columns(2)
            with col1:
                acc_name = st.text_input("Account Name")
            with col2:
                acc_urn = st.text_input("Person URN")

            acc_token = st.text_input("Access Token", type="password")

            if st.form_submit_button("Add Account", use_container_width=True, type="primary"):
                if acc_name and acc_token and acc_urn:
                    new_acc = Account(
                        platform="LinkedIn",
                        account_name=acc_name,
                        platform_user_id=acc_urn,
                        access_token=acc_token
                    )
                    db.add(new_acc)
                    db.commit()
                    st.success("Account added successfully!")
                    st.rerun()
                else:
                    st.error("Please fill all required fields.")

    # OAuth Callback Handler
    query_params = st.query_params
    auth_code = query_params.get("code")

    if auth_code:
        st.info("Processing LinkedIn Authentication...")
        try:
            token = exchange_code_for_token(auth_code)
            profile = fetch_linkedin_profile(token)

            existing_account = db.query(Account).filter(Account.platform_user_id == profile["urn"]).first()
            if not existing_account:
                new_acc = Account(
                    platform="LinkedIn",
                    account_name=profile["name"],
                    platform_user_id=profile["urn"],
                    access_token=token,
                )
                # Set the avatar separately so a stale in-memory model (before a
                # server restart picks up the new column) can't break the login.
                try:
                    new_acc.profile_picture = profile.get("picture")
                except Exception:
                    pass
                db.add(new_acc)
            else:
                existing_account.access_token = token
                try:
                    existing_account.profile_picture = profile.get("picture")
                except Exception:
                    pass

            db.commit()
            st.success(f"Successfully linked account: {profile['name']}!")
            st.query_params.clear()
            st.rerun()

        except Exception as e:
            st.error(f"Authentication failed: {str(e)}")

# ===================================================================
# Footer with Legal Links
# ===================================================================
st.divider()
st.markdown("""
    <style>
    .footer-links {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 1.1rem;
        padding: 1.2rem 0;
        font-size: 0.78rem;
    }
    .footer-links a {
        color: var(--muted);
        text-decoration: none;
        font-weight: 500;
        transition: color 0.2s ease;
    }
    .footer-links a:hover {
        color: var(--ink-2);
        text-decoration: underline;
    }
    .footer-separator {
        color: var(--line);
        font-size: 0.7rem;
    }
    .footer-copyright {
        text-align: center;
        color: var(--muted);
        font-size: 0.72rem;
        margin-top: 0.8rem;
    }
    </style>
    <div class="footer-links">
        <a href="/Privacy_Policy" target="_self">Privacy Policy</a>
        <span class="footer-separator">•</span>
        <a href="/Terms_of_Service" target="_self">Terms of Service</a>
        <span class="footer-separator">•</span>
        <a href="/Data_Deletion" target="_self">Data Deletion</a>
    </div>
    <div class="footer-copyright">© 2026 Social Media Automation. All rights reserved.</div>
""", unsafe_allow_html=True)
