import os
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.dataset import Dataset
from app.models.report import Report
from app.models.user import User
from app.auth.dependencies import get_current_user
from app.services.dataset_service import read_dataset, compute_kpis
from app.reports.pdf_generator import generate_pdf_report
from app.reports.excel_generator import generate_excel_report

router = APIRouter(prefix="/api/reports", tags=["reports"])

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "generated_reports")
os.makedirs(REPORTS_DIR, exist_ok=True)


def _get_owned_dataset(dataset_id: int, db: Session, user: User) -> Dataset:
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.owner_id == user.id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset


@router.get("/{dataset_id}/pdf")
def export_pdf(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = _get_owned_dataset(dataset_id, db, user)
    df = read_dataset(dataset.file_path)
    roles = json.loads(dataset.columns_json or "{}")
    kpis = compute_kpis(df, roles)
    recent_rows = df.tail(10).fillna("").to_dict(orient="records")

    filename = f"InsightAI_Report_{uuid.uuid4().hex[:8]}.pdf"
    output_path = os.path.join(REPORTS_DIR, filename)
    generate_pdf_report(output_path, dataset.dataset_type, kpis, recent_rows)

    db.add(Report(owner_id=user.id, dataset_id=dataset.id, file_name=filename, file_path=output_path, format="pdf"))
    db.commit()

    return FileResponse(output_path, media_type="application/pdf", filename=filename)


@router.get("/{dataset_id}/excel")
def export_excel(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = _get_owned_dataset(dataset_id, db, user)
    df = read_dataset(dataset.file_path)
    roles = json.loads(dataset.columns_json or "{}")
    kpis = compute_kpis(df, roles)

    filename = f"InsightAI_Export_{uuid.uuid4().hex[:8]}.xlsx"
    output_path = os.path.join(REPORTS_DIR, filename)
    generate_excel_report(output_path, df, kpis)

    db.add(Report(owner_id=user.id, dataset_id=dataset.id, file_name=filename, file_path=output_path, format="excel"))
    db.commit()

    return FileResponse(
        output_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=filename,
    )
