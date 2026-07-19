import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.dataset import Dataset
from app.models.user import User
from app.auth.dependencies import get_current_user
from app.schemas.dataset import DashboardResponse
from app.services.dataset_service import read_dataset, compute_kpis, generate_charts

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/{dataset_id}", response_model=DashboardResponse)
def get_dashboard(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.owner_id == user.id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = read_dataset(dataset.file_path)
    roles = json.loads(dataset.columns_json or "{}")

    kpis = compute_kpis(df, roles)
    charts = generate_charts(df, roles)
    recent_rows = df.tail(10).fillna("").to_dict(orient="records")

    return DashboardResponse(
        dataset_id=dataset.id,
        dataset_type=dataset.dataset_type,
        kpis=kpis,
        charts=charts,
        recent_rows=recent_rows,
    )
