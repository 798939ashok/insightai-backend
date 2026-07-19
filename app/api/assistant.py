import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.dataset import Dataset
from app.models.user import User
from app.auth.dependencies import get_current_user
from app.schemas.assistant import AssistantQueryRequest, AssistantQueryResponse
from app.services.dataset_service import read_dataset
from app.ai.gemini_service import answer_question

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("/query", response_model=AssistantQueryResponse)
def query_assistant(payload: AssistantQueryRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = db.query(Dataset).filter(Dataset.owner_id == user.id)
    dataset = (
        query.filter(Dataset.id == payload.dataset_id).first()
        if payload.dataset_id
        else query.order_by(Dataset.uploaded_at.desc()).first()
    )

    if not dataset:
        raise HTTPException(
            status_code=400,
            detail="No dataset found. Please upload a CSV/Excel file or connect a database first.",
        )

    df = read_dataset(dataset.file_path)
    roles = json.loads(dataset.columns_json or "{}")

    try:
        answer, chart_option = answer_question(payload.question, df, roles)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return AssistantQueryResponse(answer=answer, chart_option=chart_option)
