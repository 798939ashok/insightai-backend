# InsightAI Backend (FastAPI)

## Setup

```bash
cd insightai-backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate   uvicorn main:app --reload --port 8000
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and fill in:
- `GEMINI_API_KEY` — free tier key from https://aistudio.google.com/app/apikey
- `MYSQL_HOST`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` — your local MySQL for InsightAI's own data (users, datasets, reports)
- `JWT_SECRET` — any long random string

Create the MySQL database (tables are auto-created on first run):
```sql
CREATE DATABASE insightai;
```

## Run

```bash
uvicorn main:app --reload --port 8000
```

- API base: http://localhost:8000
- Interactive docs (Swagger): http://localhost:8000/docs

## Project structure

```
app/
  api/          # route handlers (auth, upload, dashboard, database, assistant, reports)
  auth/         # JWT + password hashing
  models/       # SQLAlchemy models (User, Dataset, Report)
  schemas/      # Pydantic request/response models
  services/     # dataset detection/KPI logic, MySQL connector
  ai/           # Gemini integration
  charts/       # ECharts option builders
  reports/      # PDF/Excel generators
  database/     # DB session/engine
  utils/        # settings/config
main.py         # app entry point, CORS, router registration
```

## Notes for the viva

- Dataset type detection (`app/services/dataset_service.py`) is keyword-based
  over column names — no ML model, deliberately simple and explainable.
- The AI Assistant never lets Gemini invent numbers: `gemini_service.py`
  pre-computes real aggregates with pandas and only lets Gemini phrase the
  answer from that summary.
- CORS is enabled for `FRONTEND_ORIGIN` only (set in `.env`), not `*`.
