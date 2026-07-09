import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from pymongo.database import Database

from api.deps import get_db
from api.schemas import AccountOut, ManualAccountCreate, AuthUrlResponse
from src.database.models import new_account
from src.publisher.linkedin_auth import get_authorization_url, exchange_code_for_token, fetch_linkedin_profile

router = APIRouter(prefix="/api/accounts", tags=["accounts"])

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")


def _out(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "platform": doc.get("platform", ""),
        "account_name": doc.get("account_name", ""),
        "platform_user_id": doc.get("platform_user_id"),
        "profile_picture": doc.get("profile_picture"),
        "is_active": int(bool(doc.get("is_active", True))),
    }


@router.get("", response_model=list[AccountOut])
def list_accounts(db: Database = Depends(get_db)):
    return [_out(a) for a in db["accounts"].find()]


@router.post("", response_model=AccountOut, status_code=201)
def add_account(body: ManualAccountCreate, db: Database = Depends(get_db)):
    doc = new_account(
        db,
        platform="LinkedIn",
        account_name=body.account_name,
        access_token=body.access_token,
        platform_user_id=body.platform_user_id,
    )
    db["accounts"].insert_one(doc)
    return _out(doc)


@router.delete("/{account_id}")
def delete_account(account_id: int, db: Database = Depends(get_db)):
    result = db["accounts"].delete_one({"id": account_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"deleted": account_id}


@router.get("/linkedin/authorize", response_model=AuthUrlResponse)
def linkedin_authorize(db: Database = Depends(get_db)):
    client_id = os.getenv("LINKEDIN_CLIENT_ID", "")
    configured = bool(client_id)
    auth_url = get_authorization_url(db) if configured else ""
    return {"auth_url": auth_url, "configured": configured}


@router.get("/linkedin/callback")
def linkedin_callback(code: str = "", state: str = "", error: str = "",
                      db: Database = Depends(get_db)):
    # Surface LinkedIn-side errors (user denied, etc.)
    if error:
        return RedirectResponse(f"{FRONTEND_URL}/accounts?error={error}")

    # CSRF validation — state must match a nonce we issued and hasn't expired
    if not state or not db["oauth_states"].find_one_and_delete({"state": state}):
        return RedirectResponse(f"{FRONTEND_URL}/accounts?error=InvalidState")

    try:
        token_data = exchange_code_for_token(code)
        access_token = token_data.get("access_token", "")
        if not access_token:
            return RedirectResponse(f"{FRONTEND_URL}/accounts?error=NoToken")

        profile = fetch_linkedin_profile(access_token)
        urn = profile.get("urn") or ""
        name = profile.get("name") or "LinkedIn User"
        picture = profile.get("picture")

        existing = db["accounts"].find_one({"platform_user_id": urn}) if urn else None
        if existing:
            db["accounts"].update_one(
                {"platform_user_id": urn},
                {"$set": {
                    "access_token": access_token,
                    "account_name": name,
                    "profile_picture": picture,
                    "is_active": True,
                }},
            )
        else:
            doc = new_account(db, "LinkedIn", name, access_token, urn, picture)
            db["accounts"].insert_one(doc)

        return RedirectResponse(f"{FRONTEND_URL}/accounts?connected=1")
    except Exception as exc:
        return RedirectResponse(f"{FRONTEND_URL}/accounts?error={type(exc).__name__}")
