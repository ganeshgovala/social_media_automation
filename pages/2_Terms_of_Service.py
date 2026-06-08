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

st.markdown("# Terms of Service")
st.markdown('<p class="meta">Last Updated: June 2026</p>', unsafe_allow_html=True)

st.markdown("""
Welcome to Social Media Automation.

By accessing or using our platform, you agree to these Terms of Service.

## Service Description

Social Media Automation enables users to create, schedule, manage, and publish content on supported social media platforms.

## User Responsibilities

You agree to:

- Provide accurate information.
- Comply with all applicable laws.
- Follow the terms and policies of connected social media platforms.
- Not use the platform for unlawful, harmful, misleading, or abusive activities.

## Third-Party Platforms

Our services depend on third-party platforms such as Meta, Instagram, Facebook, LinkedIn, and others.

We are not responsible for:

- Changes to third-party APIs.
- Account restrictions imposed by third parties.
- Downtime or interruptions caused by third-party services.

## Content Ownership

Users retain ownership of content uploaded or created through the platform.

You grant us limited permission to process and publish content solely for providing the requested services.

## Limitation of Liability

The platform is provided "as is" without warranties of any kind.

We shall not be liable for indirect, incidental, or consequential damages arising from the use of the platform.

## Account Suspension

We reserve the right to suspend or terminate accounts that violate these terms.

## Modifications

We may modify these terms from time to time. Continued use of the platform constitutes acceptance of updated terms.

## Contact

For questions regarding these Terms:

Email: [support@yourdomain.com](mailto:support@yourdomain.com)
""")
