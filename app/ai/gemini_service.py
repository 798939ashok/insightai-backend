"""Answers natural-language questions about a dataset using Gemini, but
never lets the model invent numbers: we compute the actual aggregates in
pandas first, hand Gemini only that pre-computed summary as context, and
instruct it to answer strictly from what it was given.
"""
import json
import pandas as pd
import google.generativeai as genai

from app.utils.config import settings
from app.charts.chart_builder import bar_chart, line_chart

_configured = False

DEVELOPER_INFO = """
PROJECT: InsightAI — an AI-powered Business Intelligence platform (React + FastAPI + MySQL + Gemini).
DEVELOPER: Ashok, a final-year B.Tech Computer Science & Engineering student at
Amrita Sai Institute of Science and Technology, Paritala. He built this as his
final-year project. His background spans Java/Spring Boot backend development,
Python, Big Data Analytics (Hadoop, Hive, PySpark), and full-stack web development,
including a Java Developer Internship at Infosys Springboard. He is interested in
AI-assisted software development and has built several other projects including
an e-commerce platform (Eco Bazaar) and various AI-integrated applications.
"""


def _ensure_configured():
    global _configured
    if not _configured:
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not set in the backend .env file")
        genai.configure(api_key=settings.GEMINI_API_KEY)
        _configured = True


def _build_data_summary(df: pd.DataFrame, roles: dict) -> str:
    """Compresses the dataframe into a small, factual text block Gemini can
    reason over — total rows, column list, and pre-computed aggregates —
    rather than dumping raw rows (keeps it accurate and token-cheap)."""
    lines = [f"Total rows: {len(df)}", f"Columns: {', '.join(df.columns)}"]

    if "revenue" in roles:
        rev = pd.to_numeric(df[roles["revenue"]], errors="coerce")
        lines.append(f"Total {roles['revenue']}: {rev.sum():,.2f}")
        lines.append(f"Average {roles['revenue']}: {rev.mean():,.2f}")
        lines.append(f"Max {roles['revenue']}: {rev.max():,.2f}")
        lines.append(f"Min {roles['revenue']}: {rev.min():,.2f}")

    if "category" in roles and "revenue" in roles:
        grp = df.groupby(roles["category"])[roles["revenue"]].sum().sort_values(ascending=False)
        lines.append(f"{roles['category']} breakdown (by {roles['revenue']}): " + json.dumps(grp.round(2).to_dict()))

    if "region" in roles and "revenue" in roles:
        grp = df.groupby(roles["region"])[roles["revenue"]].sum().sort_values(ascending=False)
        lines.append(f"{roles['region']} breakdown (by {roles['revenue']}): " + json.dumps(grp.round(2).to_dict()))

    if "date" in roles and "revenue" in roles:
        tmp = df.copy()
        tmp[roles["date"]] = pd.to_datetime(tmp[roles["date"]], errors="coerce")
        monthly = tmp.dropna(subset=[roles["date"]]).groupby(tmp[roles["date"]].dt.to_period("M"))[roles["revenue"]].sum()
        lines.append("Monthly trend: " + json.dumps({str(k): round(v, 2) for k, v in monthly.items()}))

    # Give the model a small, real sample of actual rows (top-ranked by
    # whichever numeric column is most relevant) so it can answer "top N"
    # / "which X has the highest Y" questions with real values instead of
    # refusing or guessing.
    rank_col = roles.get("revenue") or roles.get("metric")
    if rank_col:
        label_cols = [c for c in [roles.get("category"), df.columns[0]] if c and c in df.columns]
        cols_to_show = list(dict.fromkeys(label_cols + [rank_col]))[:4]
        top_rows = df[cols_to_show].copy()
        top_rows[rank_col] = pd.to_numeric(top_rows[rank_col], errors="coerce")
        top_rows = top_rows.dropna(subset=[rank_col]).sort_values(rank_col, ascending=False).head(10)
        lines.append(f"Top 10 rows by {rank_col}: " + top_rows.to_json(orient="records"))

    return "\n".join(lines)


def _maybe_build_chart(question: str, df: pd.DataFrame, roles: dict):
    """Very small heuristic: if the question implies a trend or comparison
    and we have the right columns, attach a real chart built from actual
    aggregates (never from the LLM's own output)."""
    q = question.lower()
    if any(w in q for w in ["trend", "over time", "monthly", "by month"]) and "date" in roles and "revenue" in roles:
        tmp = df.copy()
        tmp[roles["date"]] = pd.to_datetime(tmp[roles["date"]], errors="coerce")
        monthly = tmp.dropna(subset=[roles["date"]]).groupby(tmp[roles["date"]].dt.to_period("M"))[roles["revenue"]].sum()
        return line_chart([str(p) for p in monthly.index], monthly.values.tolist())

    if any(w in q for w in ["compare", "category", "categories", "breakdown"]) and "category" in roles and "revenue" in roles:
        grp = df.groupby(roles["category"])[roles["revenue"]].sum().sort_values(ascending=False).head(8)
        return bar_chart(grp.index.astype(str).tolist(), grp.values.tolist())

    return None


def answer_question(question: str, df: pd.DataFrame, roles: dict) -> tuple[str, dict | None]:
    _ensure_configured()

    data_summary = _build_data_summary(df, roles)
    chart_option = _maybe_build_chart(question, df, roles)

    system_instruction = (
        "You are the AI assistant inside InsightAI, a business intelligence platform. "
        "You have two knowledge sources, used for different kinds of questions:\n\n"
        f"1) PROJECT/DEVELOPER INFO (use ONLY if the user explicitly asks who built "
        f"this project, who the developer is, or about the app/platform itself):\n{DEVELOPER_INFO}\n\n"
        f"2) DATA SUMMARY (use this for business/data questions about the uploaded "
        f"dataset — revenue, sales, categories, trends, etc.):\n{data_summary}\n\n"
        "IMPORTANT: Do not mention the developer or project info unless the user "
        "specifically asks about them. For greetings like 'hi' or 'hello', just "
        "greet the user briefly and ask what they'd like to know about their data "
        "— do not volunteer developer/project details unprompted. For business/"
        "data questions, answer using ONLY the DATA SUMMARY above and never invent "
        "numbers not derivable from it — if it lacks enough information, say so "
        "plainly instead of guessing. Keep answers concise (2-4 sentences) and in "
        "a friendly, business tone."
    )

    model = genai.GenerativeModel(model_name="gemini-flash-latest", system_instruction=system_instruction)
    response = model.generate_content(question)

    return response.text.strip(), chart_option
