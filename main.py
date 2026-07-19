from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.session import Base, engine
from app.utils.config import settings

# Import models so Base.metadata knows about them before create_all runs
from app import models  # noqa: F401

from app.api import auth, upload, dashboard, database, assistant, reports, users, admin

app = FastAPI(
    title="InsightAI",
    description="AI Powered Business Intelligence Platform",
    version="1.0.0",
)

# --- CORS -------------------------------------------------------------
# Frontend (Vite dev server, default localhost:5173) and backend
# (localhost:8000) run on different origins, so the browser blocks requests
# between them unless we explicitly allow it here. FRONTEND_ORIGIN is read
# from .env so this can point at the deployed frontend URL in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Database -----------------------------------------------------------
# Creates tables on startup if they don't exist yet. Fine for a student
# project; a real production app would use Alembic migrations instead.
Base.metadata.create_all(bind=engine)

# --- Routers --------------------------------------------------------------
app.include_router(auth.router)
app.include_router(upload.router)
app.include_router(dashboard.router)
app.include_router(database.router)
app.include_router(assistant.router)
app.include_router(reports.router)
app.include_router(users.router)
app.include_router(admin.router)


@app.get("/")
def root():
    return {"status": "InsightAI backend is running", "docs": "/docs"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    # Lets you run this the Flask-style way too: `python main.py`
    # (equivalent to `uvicorn main:app --reload --port 8000`)
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)