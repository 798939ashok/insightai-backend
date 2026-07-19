import os
import json
import shutil
import uuid

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.dataset import Dataset
from app.models.user import User
from app.auth.dependencies import get_current_user
from app.schemas.dataset import DatasetUploadResponse
from app.services.dataset_service import analyze_file

router = APIRouter(prefix="/api/upload", tags=["upload"])

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploaded_files")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_CSV = {".csv"}
ALLOWED_EXCEL = {".xlsx", ".xls"}
MAX_FILE_SIZE_MB = 25


def _save_and_analyze(file: UploadFile, allowed_ext: set, db: Session, user: User) -> DatasetUploadResponse:
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_ext:
        raise HTTPException(status_code=400, detail=f"Only {', '.join(allowed_ext)} files are allowed")

    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(UPLOAD_DIR, safe_name)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    if os.path.getsize(dest_path) > MAX_FILE_SIZE_MB * 1024 * 1024:
        os.remove(dest_path)
        raise HTTPException(status_code=400, detail=f"File exceeds {MAX_FILE_SIZE_MB}MB limit")

    try:
        df, dataset_type, roles, kpis, charts, questions = analyze_file(dest_path)
    except Exception as exc:
        os.remove(dest_path)
        raise HTTPException(status_code=400, detail=f"Could not parse file: {exc}")

    dataset = Dataset(
        owner_id=user.id,
        filename=file.filename,
        file_path=dest_path,
        dataset_type=dataset_type,
        columns_json=json.dumps(roles),
        row_count=len(df),
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    return DatasetUploadResponse(
        dataset_id=dataset.id,
        filename=file.filename,
        dataset_type=dataset_type,
        row_count=len(df),
        columns=list(df.columns),
        suggested_questions=questions,
    )


@router.post("/csv", response_model=DatasetUploadResponse)
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _save_and_analyze(file, ALLOWED_CSV, db, user)


@router.post("/excel", response_model=DatasetUploadResponse)
def upload_excel(file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _save_and_analyze(file, ALLOWED_EXCEL, db, user)


@router.get("/latest")
def get_latest_dataset(file_type: str = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = db.query(Dataset).filter(Dataset.owner_id == user.id)
    if file_type == "csv":
        query = query.filter(Dataset.filename.ilike("%.csv"))
    elif file_type == "excel":
        query = query.filter((Dataset.filename.ilike("%.xlsx")) | (Dataset.filename.ilike("%.xls")))

    dataset = query.order_by(Dataset.uploaded_at.desc()).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="No dataset uploaded yet")
    return {"dataset_id": dataset.id, "filename": dataset.filename, "dataset_type": dataset.dataset_type}