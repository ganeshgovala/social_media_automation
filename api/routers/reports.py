"""Weekly Reports endpoints — list + generate."""

from fastapi import APIRouter, Depends
from pymongo.database import Database

from api.deps import get_db
from src.services.report_service import get_weekly_reports, generate_weekly_report

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("")
def list_reports(limit: int = 12, db: Database = Depends(get_db)):
    return get_weekly_reports(db, limit=limit)


@router.post("/generate", status_code=201)
def generate(db: Database = Depends(get_db)):
    doc = generate_weekly_report(db)
    doc.pop("_id", None)
    return {"ok": True, "report": doc}
