import streamlit as st

# Inject the design system CSS
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,600;12..96,700;12..96,800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    :root {
        --bg:        #f2f1ee;
        --surface:   #ffffff;
        --surface-2: #faf9f7;
        --ink:       #18120f;
        --ink-2:     #4b4540;
        --muted:     #908a83;
        --line:      #ece8e2;
        --accent:    #ee5a3c;
        --accent-2:  #f5784f;
        --accent-soft:#fcebe4;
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
    }

    * { font-family: 'Plus Jakarta Sans', -apple-system, sans-serif; }

    html, body, [data-testid="stAppViewContainer"] {
        background-color: var(--bg) !important;
        color: var(--ink) !important;
    }

    [data-testid="stHeader"] { background: transparent !important; height: 0; }
    [data-testid="stMainBlockContainer"], .block-container {
        padding-top: 2.2rem !important;
        padding-bottom: 3rem !important;
        max-width: 900px;
    }

    h1, h2, h3 {
        font-family: 'Bricolage Grotesque', sans-serif !important;
        letter-spacing: -0.02em;
        color: var(--ink);
    }

    h1 { color: var(--accent); font-size: 2.2rem; margin-bottom: 0.5rem; }
    h2 { font-size: 1.35rem; margin-top: 1.8rem; margin-bottom: 1rem; }

    p { line-height: 1.6; color: var(--ink-2); }
    
    ul { margin: 1rem 0; padding-left: 1.5rem; }
    li { margin: 0.6rem 0; line-height: 1.6; }

    a { color: var(--accent); text-decoration: none; font-weight: 600; }
    a:hover { text-decoration: underline; }

    .meta { color: var(--muted); font-size: 0.95rem; font-weight: 600; }

    .warning-box {
        background-color: #fbefd6;
        border-left: 4px solid #e2940f;
        padding: 1rem 1.2rem;
        border-radius: 8px;
        margin: 1.5rem 0;
        color: var(--ink);
    }

    .warning-box strong { color: #e2940f; }

    .steps-box {
        background-color: var(--surface);
        border-left: 4px solid var(--accent);
        padding: 1.2rem 1.4rem;
        border-radius: 8px;
        margin: 1.5rem 0;
    }

    code {
        background-color: #f5f5f5;
        padding: 0.2rem 0.5rem;
        border-radius: 4px;
        font-family: 'Monaco', 'Courier New', monospace;
    }
    </style>
    """, unsafe_allow_html=True)

st.markdown("# Data Deletion Instructions")
st.markdown('<p class="meta">Last Updated: June 2026</p>', unsafe_allow_html=True)

st.markdown("""
Users may request deletion of their account and associated data at any time.

## How to Request Deletion

To request deletion of your data:

1. Send an email to [support@yourdomain.com](mailto:support@yourdomain.com)
2. Use the subject line **Data Deletion Request**
3. Include the email address associated with your account
""")

st.markdown("""
<div class="steps-box">
<strong>📧 Email Template:</strong><br>
Subject: Data Deletion Request<br>
Body: Please delete all data associated with my account: [your@email.com]
</div>
""", unsafe_allow_html=True)

st.markdown("""
## What Will Be Deleted

Upon verification, we will delete:

- User account information.
- Connected social media account information.
- Scheduled posts.
- Generated content stored on our platform.
- Associated user data that is no longer required for legal or operational purposes.

## Processing Time

Data deletion requests are typically processed within 30 days.

## Retained Information

Certain information may be retained where required by law, security obligations, fraud prevention requirements, or legitimate business purposes.
""")

st.markdown("""
<div class="warning-box">
⚠️ <strong>Important:</strong> Data deletion is permanent and cannot be reversed. We recommend backing up any important information before submitting your deletion request.
</div>
""", unsafe_allow_html=True)

st.markdown("""
## Contact

For questions regarding data deletion:

Email: [support@yourdomain.com](mailto:support@yourdomain.com)
""")
