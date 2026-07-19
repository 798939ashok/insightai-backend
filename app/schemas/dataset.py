from pydantic import BaseModel
from typing import List, Dict, Any, Optional


class DatasetUploadResponse(BaseModel):
    dataset_id: int
    filename: str
    dataset_type: str
    row_count: int
    columns: List[str]
    suggested_questions: List[str]


class KPI(BaseModel):
    label: str
    value: str
    delta: Optional[float] = None


class ChartData(BaseModel):
    title: str
    chart_type: str  # bar | line | pie
    option: Dict[str, Any]  # ready-to-render Apache ECharts option object


class DashboardResponse(BaseModel):
    dataset_id: int
    dataset_type: str
    kpis: List[KPI]
    charts: List[ChartData]
    recent_rows: List[Dict[str, Any]]
