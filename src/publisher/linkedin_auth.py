import os
import requests
from dotenv import load_dotenv

load_dotenv()

LINKEDIN_CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID")
LINKEDIN_CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET")
LINKEDIN_REDIRECT_URI = os.getenv("LINKEDIN_REDIRECT_URI", "http://localhost:8501")

def get_authorization_url():
    """Generate the LinkedIn OAuth URL for the user to click."""
    url = "https://www.linkedin.com/oauth/v2/authorization"
    params = {
        "response_type": "code",
        "client_id": LINKEDIN_CLIENT_ID,
        "redirect_uri": LINKEDIN_REDIRECT_URI,
        "state": "social_automation",
        "scope": "w_member_social profile openid"
    }
    from urllib.parse import urlencode
    return f"{url}?{urlencode(params)}"

def exchange_code_for_token(auth_code):
    """Exchange auth code for access token."""
    url = "https://www.linkedin.com/oauth/v2/accessToken"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {
        "grant_type": "authorization_code",
        "code": auth_code,
        "redirect_uri": LINKEDIN_REDIRECT_URI,
        "client_id": LINKEDIN_CLIENT_ID,
        "client_secret": LINKEDIN_CLIENT_SECRET,
    }
    
    response = requests.post(url, headers=headers, data=data)
    response.raise_for_status()
    return response.json().get("access_token")

def fetch_linkedin_profile(access_token):
    """Fetch user profile to get their URN and Name."""
    url = "https://api.linkedin.com/v2/userinfo"
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    # Note: Depending on approved scopes, userinfo vs me endpoint may vary. 
    # OpenID scope uses userinfo.
    response = requests.get(url, headers=headers)
    
    if response.status_code != 200:
        # Fallback to the old /me endpoint just in case
        url_me = "https://api.linkedin.com/v2/me"
        resp_me = requests.get(url_me, headers=headers)
        if resp_me.status_code == 200:
            data = resp_me.json()
            return {
                "name": f"{data.get('localizedFirstName')} {data.get('localizedLastName')}",
                "urn": f"urn:li:person:{data.get('id')}",
                "picture": None
            }
        response.raise_for_status()

    data = response.json()
    return {
        "name": data.get("name"),
        "urn": f"urn:li:person:{data.get('sub')}",
        "picture": data.get("picture")  # OpenID userinfo returns the avatar URL
    }
