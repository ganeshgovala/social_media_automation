import os
import secrets
from datetime import datetime
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

load_dotenv()

LINKEDIN_CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID")
LINKEDIN_CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET")
LINKEDIN_REDIRECT_URI = os.getenv(
    "LINKEDIN_REDIRECT_URI",
    "http://localhost:8001/api/accounts/linkedin/callback",
)


def get_authorization_url(db) -> str:
    """Generate a LinkedIn OAuth URL with a fresh per-request CSRF nonce."""
    nonce = secrets.token_urlsafe(32)
    db["oauth_states"].insert_one({"state": nonce, "created_at": datetime.utcnow()})
    params = {
        "response_type": "code",
        "client_id": LINKEDIN_CLIENT_ID,
        "redirect_uri": LINKEDIN_REDIRECT_URI,
        "state": nonce,
        "scope": "w_member_social profile openid",
    }
    return f"https://www.linkedin.com/oauth/v2/authorization?{urlencode(params)}"


def exchange_code_for_token(auth_code) -> dict:
    """Exchange auth code for token dict (contains access_token, expires_in, etc.)."""
    data = {
        "grant_type": "authorization_code",
        "code": auth_code,
        "redirect_uri": LINKEDIN_REDIRECT_URI,
        "client_id": LINKEDIN_CLIENT_ID,
        "client_secret": LINKEDIN_CLIENT_SECRET,
    }
    response = requests.post(
        "https://www.linkedin.com/oauth/v2/accessToken",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data=data,
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def fetch_linkedin_profile(access_token) -> dict:
    """Fetch user profile via OpenID userinfo endpoint."""
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers=headers,
        timeout=15,
    )
    if response.status_code != 200:
        # Fallback to the older /me endpoint
        resp_me = requests.get(
            "https://api.linkedin.com/v2/me",
            headers=headers,
            timeout=15,
        )
        if resp_me.status_code == 200:
            data = resp_me.json()
            return {
                "name": f"{data.get('localizedFirstName', '')} {data.get('localizedLastName', '')}".strip(),
                "urn": f"urn:li:person:{data.get('id')}",
                "picture": None,
            }
        response.raise_for_status()

    data = response.json()
    return {
        "name": data.get("name"),
        "urn": f"urn:li:person:{data.get('sub')}",
        "picture": data.get("picture"),
    }
