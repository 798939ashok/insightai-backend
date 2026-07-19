from fastapi import APIRouter, Depends, HTTPException

from app.models.user import User
from app.auth.dependencies import get_current_user
from app.schemas.assistant import DatabaseConnectRequest, DatabaseConnectResponse, DatabaseDashboardRequest
from app.schemas.dataset import DashboardResponse
from app.services.mysql_connector import test_connection_and_list_tables, load_table_as_dataframe
from app.services.dataset_service import detect_dataset_type, detect_column_roles, compute_kpis, generate_charts

router = APIRouter(prefix="/api/database", tags=["database"])


@router.post("/connect", response_model=DatabaseConnectResponse)
def connect_database(payload: DatabaseConnectRequest, user: User = Depends(get_current_user)):
    try:
        tables = test_connection_and_list_tables(
            payload.host, payload.port, payload.database, payload.username, payload.password
        )
    except ConnectionError as exc:
        raise HTTPException(status_code=400, detail=f"Connection failed: {exc}")

    return DatabaseConnectResponse(connected=True, tables=tables)


@router.post("/dashboard", response_model=DashboardResponse)
def generate_dashboard_from_db(payload: DatabaseDashboardRequest, user: User = Depends(get_current_user)):
    # Re-validate the requested table actually exists in this DB before
    # querying it, so we never interpolate an unchecked name into SQL.
    try:
        real_tables = test_connection_and_list_tables(
            payload.host, payload.port, payload.database, payload.username, payload.password
        )
    except ConnectionError as exc:
        raise HTTPException(status_code=400, detail=f"Connection failed: {exc}")

    invalid = [t for t in payload.tables if t not in real_tables]
    if invalid:
        raise HTTPException(status_code=400, detail=f"Unknown table(s): {', '.join(invalid)}")

    try:
        df = load_table_as_dataframe(
            payload.host, payload.port, payload.database, payload.username, payload.password, payload.tables
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read table data: {exc}")

    dataset_type = detect_dataset_type(df)
    roles = detect_column_roles(df)
    kpis = compute_kpis(df, roles)
    charts = generate_charts(df, roles)
    recent_rows = df.tail(10).fillna("").to_dict(orient="records")

    return DashboardResponse(
        dataset_id=0,  # not a stored dataset — generated live from the DB connection
        dataset_type=dataset_type,
        kpis=kpis,
        charts=charts,
        recent_rows=recent_rows,
    )