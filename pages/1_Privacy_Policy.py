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
    </style>
    """, unsafe_allow_html=True)

st.markdown("# Privacy Policy")
st.markdown('<p class="meta">Last Updated: June 2026</p>', unsafe_allow_html=True)

st.markdown("""
Social Media Automation ("we", "our", or "us") provides tools that allow users to create, schedule, and publish content to social media platforms.

## Information We Collect

When you use our platform, we may collect:

- Account information such as name and email address.
- Social media account information that you authorize us to access.
- Content, images, videos, captions, and scheduling information you create using our platform.
- Usage and analytics information related to platform activity.

## How We Use Information

We use collected information to:

- Provide social media publishing and scheduling services.
- Authenticate users and connected social media accounts.
- Improve platform functionality and user experience.
- Comply with legal obligations.

## Third-Party Services

Our platform integrates with third-party services including Meta (Facebook and Instagram), LinkedIn, and other social media platforms.

Your use of these connected services is also governed by their respective privacy policies.

## Data Storage and Security

We take reasonable measures to protect user data from unauthorized access, disclosure, alteration, or destruction.

## Data Retention

We retain user data only as long as necessary to provide our services or comply with legal requirements.

## User Rights

Users may request access, correction, or deletion of their personal information at any time.

## Contact

For privacy-related inquiries, contact:

Email: [support@yourdomain.com](mailto:support@yourdomain.com)

## Changes to This Policy

We may update this Privacy Policy periodically. Continued use of the platform constitutes acceptance of any changes.
""")
