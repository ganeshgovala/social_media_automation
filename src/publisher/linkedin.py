import requests
import logging

logger = logging.getLogger(__name__)

class LinkedInPublisher:
    def __init__(self, access_token, person_urn):
        self.access_token = access_token
        self.person_urn = person_urn
        self.headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }
        self.api_url = 'https://api.linkedin.com/v2/ugcPosts'

    def publish_text_post(self, text_content):
        """
        Publishes a simple text post to LinkedIn.
        """
        payload = {
            "author": self.person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": text_content
                    },
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            }
        }

        try:
            response = requests.post(self.api_url, headers=self.headers, json=payload, timeout=15)
            response.raise_for_status()
            
            # 201 Created is the expected success response from LinkedIn
            if response.status_code == 201:
                post_id = response.headers.get("x-restli-id", "Unknown ID")
                logger.info(f"Successfully published to LinkedIn. Post ID: {post_id}")
                return {"success": True, "post_url": f"urn:li:share:{post_id}", "error": None}
            else:
                return {"success": False, "post_url": None, "error": response.text}
                
        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            if hasattr(e, 'response') and e.response is not None:
                error_msg += f" - Response: {e.response.text}"
            logger.error(f"LinkedIn Publishing Error: {error_msg}")
            return {"success": False, "post_url": None, "error": error_msg}

if __name__ == "__main__":
    # Test runner
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    token = os.getenv("LINKEDIN_ACCESS_TOKEN", "dummy")
    urn = os.getenv("LINKEDIN_PERSON_URN", "urn:li:person:dummy")
    
    publisher = LinkedInPublisher(token, urn)
    print("Publisher initialized. Provide valid tokens in .env to test actual publishing.")
