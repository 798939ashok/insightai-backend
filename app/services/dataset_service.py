"""Reads an uploaded CSV/Excel file and automatically works out:
  1. what kind of business dataset it is (Sales, HR, Finance, Inventory...)
  2. which columns represent revenue, quantity, category, date, region etc.
  3. sensible KPIs and charts to show for that dataset type

The detection is intentionally heuristic (keyword matching over column
names + dtype checks) rather than a trained classifier — it's fast, has
zero external dependencies, and is easy to explain in a viva.
"""
import re
import pandas as pd
from typing import Dict, List, Tuple

from app.charts.chart_builder import bar_chart, line_chart, pie_chart, gauge_chart, funnel_chart, radar_chart

# Keyword sets used to guess both the dataset "type" and the role each column plays.
DATASET_KEYWORDS = {
    "Sales": ["sales", "revenue", "order", "product", "customer", "price"],
    "HR": ["employee", "salary", "department", "designation", "attendance", "leave"],
    "Finance": ["expense", "income", "budget", "transaction", "account", "profit", "loss"],
    "Inventory": ["stock", "warehouse", "inventory", "sku", "supplier", "reorder"],
    "Student": ["student", "grade", "marks", "attendance", "roll", "semester", "cgpa"],
    "Hospital": ["patient", "diagnosis", "doctor", "admission", "ward", "treatment"],
}

COLUMN_ROLE_KEYWORDS = {
    "revenue": ["revenue", "sales", "amount", "price", "total", "income", "fee", "fees", "paid", "due", "balance", "cost", "salary"],
    "quantity": ["qty", "quantity", "units", "count"],
    "category": ["category", "department", "type", "segment", "product", "genre", "class", "name"],
    "region": ["region", "state", "city", "location", "branch", "country"],
    "date": ["date", "time", "month", "year", "created", "release"],
    "profit": ["profit", "margin", "net"],
    "metric": ["score", "rating", "runtime", "duration", "views", "rank"],
}


def read_dataset(file_path: str) -> pd.DataFrame:
    if file_path.lower().endswith(".csv"):
        df = pd.read_csv(file_path)
    else:
        df = pd.read_excel(file_path)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def detect_dataset_type(df: pd.DataFrame) -> str:
    columns_lower = " ".join(df.columns).lower()
    scores = {
        name: sum(1 for kw in kws if _keyword_in_column(columns_lower, kw))
        for name, kws in DATASET_KEYWORDS.items()
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "General"


def _keyword_in_column(col_lower: str, keyword: str) -> bool:
    """Whole-word match so 'runtime' doesn't falsely match the 'time'
    keyword, 'class' doesn't match inside 'classroom', etc."""
    return re.search(rf"(?:^|[^a-z]){re.escape(keyword)}(?:[^a-z]|$)", col_lower) is not None


def detect_column_roles(df: pd.DataFrame) -> Dict[str, str]:
    """Returns {role: actual_column_name} for whichever roles were found."""
    roles = {}
    for col in df.columns:
        col_lower = col.lower()
        for role, kws in COLUMN_ROLE_KEYWORDS.items():
            if role not in roles and any(_keyword_in_column(col_lower, kw) for kw in kws):
                roles[role] = col
                break
    return roles


def compute_kpis(df: pd.DataFrame, roles: Dict[str, str]) -> List[dict]:
    kpis = []

    if "revenue" in roles:
        col = roles["revenue"]
        total = pd.to_numeric(df[col], errors="coerce").sum()
        avg = pd.to_numeric(df[col], errors="coerce").mean()
        kpis.append({"label": f"Total {col}", "value": f"₹{total:,.0f}"})
        kpis.append({"label": f"Average {col}", "value": f"₹{avg:,.0f}"})

    kpis.append({"label": "Total Records", "value": f"{len(df):,}"})

    if "quantity" in roles:
        total_qty = pd.to_numeric(df[roles["quantity"]], errors="coerce").sum()
        kpis.append({"label": "Total Units", "value": f"{total_qty:,.0f}"})

    if "category" in roles and "revenue" in roles:
        top = df.groupby(roles["category"])[roles["revenue"]].sum().idxmax()
        kpis.append({"label": "Top Category", "value": str(top)})

    # Fallback for datasets with no revenue column (e.g. content catalogs,
    # HR rosters): surface the most common category and an average metric
    # instead of leaving the dashboard nearly empty.
    if "revenue" not in roles:
        if "category" in roles:
            top_cat = df[roles["category"]].mode()
            if not top_cat.empty:
                kpis.append({"label": f"Most Common {roles['category']}", "value": str(top_cat.iloc[0])})
            kpis.append({"label": f"Unique {roles['category']}", "value": f"{df[roles['category']].nunique():,}"})
        if "metric" in roles:
            metric_vals = pd.to_numeric(df[roles["metric"]], errors="coerce")
            if metric_vals.notna().any():
                kpis.append({"label": f"Average {roles['metric']}", "value": f"{metric_vals.mean():,.1f}"})

    return kpis[:6]


ID_LIKE_KEYWORDS = ["id", "no", "sno", "number", "roll", "index", "code"]


def detect_numeric_columns(df: pd.DataFrame, roles: Dict[str, str], limit: int = 4) -> List[str]:
    """Any numeric column not already used as a named role (revenue/quantity/
    profit/metric) and not an identifier-like column (S.NO, Roll No, ID) —
    used to generate extra charts so richer datasets get more than one or
    two visuals, without charting meaningless columns like row numbers."""
    used = set(roles.values())
    extra = []
    for col in df.columns:
        if col in used:
            continue
        col_lower = col.lower()
        if any(_keyword_in_column(col_lower, kw) for kw in ID_LIKE_KEYWORDS):
            continue
        if pd.api.types.is_numeric_dtype(df[col]) and df[col].nunique() > 1:
            extra.append(col)
        if len(extra) >= limit:
            break
    return extra


def generate_charts(df: pd.DataFrame, roles: Dict[str, str]) -> List[dict]:
    """Assigns a chart TYPE based on what the data actually represents,
    the way a BI designer would — not the same bar chart repeated:
      trend over time      -> line
      category comparison  -> bar (column)
      part-of-whole share  -> donut
      ranking              -> funnel
      single overall KPI   -> gauge
      multi-metric compare -> radar
    """
    charts = []
    category_col = roles.get("category")
    primary_numeric = roles.get("revenue") or roles.get("metric")
    extra_numeric_cols = [c for c in detect_numeric_columns(df, roles) if c != primary_numeric]

    # 1) Trend over time -> LINE
    if "date" in roles and primary_numeric:
        trend = df.copy()
        trend[roles["date"]] = pd.to_datetime(trend[roles["date"]], errors="coerce")
        trend = trend.dropna(subset=[roles["date"]])
        monthly = trend.groupby(trend[roles["date"]].dt.to_period("M"))[primary_numeric].sum()
        if len(monthly) > 1:
            charts.append({
                "title": f"{primary_numeric} Trend",
                "chart_type": "line",
                "option": line_chart([str(p) for p in monthly.index], monthly.values.tolist()),
            })

    # 2) Category comparison -> BAR
    if category_col and primary_numeric:
        by_cat = (
            df.assign(_v=pd.to_numeric(df[primary_numeric], errors="coerce"))
            .groupby(category_col)["_v"].sum().dropna().sort_values(ascending=False).head(8)
        )
        if len(by_cat) > 1:
            charts.append({
                "title": f"{primary_numeric} by {category_col}",
                "chart_type": "bar",
                "option": bar_chart(by_cat.index.astype(str).tolist(), by_cat.values.tolist()),
            })

    # 3) Part-of-whole share (region, or category if no bar used it yet) -> DONUT
    share_col = roles.get("region") or (category_col if not (category_col and primary_numeric) else None)
    if share_col and primary_numeric:
        by_share = (
            df.assign(_v=pd.to_numeric(df[primary_numeric], errors="coerce"))
            .groupby(share_col)["_v"].sum().dropna().sort_values(ascending=False).head(6)
        )
        if len(by_share) > 1:
            charts.append({
                "title": f"{primary_numeric} Share by {share_col}",
                "chart_type": "donut",
                "option": pie_chart(by_share.index.astype(str).tolist(), by_share.values.tolist()),
            })
    elif category_col and not primary_numeric:
        counts = df[category_col].value_counts().head(6)
        if len(counts) > 1:
            charts.append({
                "title": f"Share of Records by {category_col}",
                "chart_type": "donut",
                "option": pie_chart(counts.index.astype(str).tolist(), counts.values.tolist()),
            })

    # 4) Ranking of category by a secondary numeric -> FUNNEL
    rank_metric = extra_numeric_cols[0] if extra_numeric_cols else None
    if category_col and rank_metric:
        ranked = (
            df.assign(_v=pd.to_numeric(df[rank_metric], errors="coerce"))
            .groupby(category_col)["_v"].mean().dropna().sort_values(ascending=False).head(6)
        )
        if len(ranked) > 1:
            charts.append({
                "title": f"{category_col} Ranked by {rank_metric}",
                "chart_type": "funnel",
                "option": funnel_chart(ranked.index.astype(str).tolist(), ranked.round(2).values.tolist()),
            })

    # 5) Single overall KPI -> GAUGE
    gauge_col = roles.get("metric") if roles.get("metric") != primary_numeric else None
    if gauge_col:
        vals = pd.to_numeric(df[gauge_col], errors="coerce").dropna()
        if not vals.empty:
            charts.append({
                "title": f"Overall Average {gauge_col}",
                "chart_type": "gauge",
                "option": gauge_chart(float(vals.mean()), float(vals.max()) * 1.1 or 100, gauge_col),
            })

    # 6) Multi-metric comparison across top categories -> RADAR
    radar_metrics = [c for c in extra_numeric_cols if c != rank_metric][:4]
    if category_col and len(radar_metrics) >= 2:
        top_categories = df[category_col].value_counts().head(5).index.tolist()
        indicators, series_data = [], []
        maxes = [pd.to_numeric(df[m], errors="coerce").max() or 1 for m in radar_metrics]
        indicators = [{"name": m, "max": round(float(mx) * 1.1, 2)} for m, mx in zip(radar_metrics, maxes)]
        for cat in top_categories:
            subset = df[df[category_col] == cat]
            values = [round(float(pd.to_numeric(subset[m], errors="coerce").mean() or 0), 2) for m in radar_metrics]
            series_data.append({"name": str(cat), "value": values})
        charts.append({
            "title": f"{category_col} Compared Across Metrics",
            "chart_type": "radar",
            "option": radar_chart(top_categories, indicators, series_data),
        })

    return charts


def suggested_questions(dataset_type: str) -> List[str]:
    base = [
        "What is the total revenue?",
        "Which category performs best?",
        "Show the monthly trend.",
    ]
    extra = {
        "Sales": ["Which product has the highest sales?", "Find low performing products."],
        "HR": ["Which department has the most employees?", "What is the average salary?"],
        "Finance": ["What is the total profit this quarter?", "Where are expenses highest?"],
        "Inventory": ["Which items are low on stock?", "Which warehouse holds the most inventory?"],
    }
    return base + extra.get(dataset_type, [])


def analyze_file(file_path: str) -> Tuple[pd.DataFrame, str, Dict[str, str], List[dict], List[dict], List[str]]:
    """One-shot pipeline: read -> detect type -> detect columns -> KPIs -> charts -> questions."""
    df = read_dataset(file_path)
    dataset_type = detect_dataset_type(df)
    roles = detect_column_roles(df)
    kpis = compute_kpis(df, roles)
    charts = generate_charts(df, roles)
    questions = suggested_questions(dataset_type)
    return df, dataset_type, roles, kpis, charts, questions