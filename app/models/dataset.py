from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.sql import func

from app.database.session import Base


class Dataset(Base):
    """Metadata for an uploaded CSV/Excel file. The parsed rows themselves
    live on disk (see UPLOAD_DIR) and are re-read with pandas on demand,
    rather than duplicated into MySQL row-by-row."""

    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    dataset_type = Column(String(50), nullable=False)  # Sales, HR, Finance, Inventory, Student, Hospital...
    columns_json = Column(Text, nullable=True)  # detected column -> role mapping, stored as JSON text
    row_count = Column(Integer, default=0)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
