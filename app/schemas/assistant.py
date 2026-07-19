from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class DatabaseConnectRequest(BaseModel):
    host: str
    port: str = "3306"
    database: str
    username: str
    password: str


class DatabaseConnectResponse(BaseModel):
    connected: bool
    tables: List[str]


class DatabaseDashboardRequest(BaseModel):
    host: str
    port: str = "3306"
    database: str
    username: str
    password: str
    tables: List[str]


class AssistantQueryRequest(BaseModel):
    question: str
    dataset_id: Optional[int] = None


class AssistantQueryResponse(BaseModel):
    answer: str
    chart_option: Optional[Dict[str, Any]] = None