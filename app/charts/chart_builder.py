"""Builds ready-to-render Apache ECharts `option` objects from plain Python
data, so the frontend never has to know about pandas or backend internals —
it just drops the returned dict straight into <ReactECharts option={...} />.
"""
from typing import List


def bar_chart(categories: List[str], values: List[float], color: str = "#0D9488") -> dict:
    return {
        "grid": {"top": 20, "right": 16, "bottom": 40, "left": 50},
        "xAxis": {"type": "category", "data": categories, "axisLabel": {"rotate": categories and len(categories) > 6 and 30 or 0}},
        "yAxis": {"type": "value"},
        "series": [{"data": values, "type": "bar", "itemStyle": {"color": color, "borderRadius": [4, 4, 0, 0]}}],
        "tooltip": {"trigger": "axis"},
    }


def line_chart(categories: List[str], values: List[float], color: str = "#0D9488") -> dict:
    return {
        "grid": {"top": 20, "right": 16, "bottom": 30, "left": 50},
        "xAxis": {"type": "category", "data": categories},
        "yAxis": {"type": "value"},
        "series": [{
            "data": values, "type": "line", "smooth": True, "symbol": "circle",
            "lineStyle": {"width": 2.5, "color": color},
            "itemStyle": {"color": color},
            "areaStyle": {"color": color, "opacity": 0.08},
        }],
        "tooltip": {"trigger": "axis"},
    }


def pie_chart(labels: List[str], values: List[float]) -> dict:
    palette = ["#0D9488", "#2563EB", "#D97706", "#7C3AED", "#E11D48", "#0891B2"]
    return {
        "tooltip": {"trigger": "item"},
        "legend": {"bottom": 0},
        "series": [{
            "type": "pie",
            "radius": ["50%", "75%"],
            "data": [{"value": v, "name": n, "itemStyle": {"color": palette[i % len(palette)]}}
                     for i, (n, v) in enumerate(zip(labels, values))],
        }],
    }


def gauge_chart(value: float, max_value: float, title: str = "") -> dict:
    """A single-value radial gauge — good for showing one KPI (e.g. average
    score, completion rate) against its possible range, PowerBI-card style."""
    return {
        "series": [{
            "type": "gauge",
            "min": 0,
            "max": round(max_value, 2) if max_value else 100,
            "progress": {"show": True, "width": 14, "itemStyle": {"color": "#0D9488"}},
            "axisLine": {"lineStyle": {"width": 14, "color": [[1, "#E2E8F0"]]}},
            "axisTick": {"show": False},
            "splitLine": {"length": 8, "lineStyle": {"color": "#CBD5E1"}},
            "axisLabel": {"fontSize": 10, "color": "#64748B"},
            "pointer": {"show": False},
            "detail": {
                "valueAnimation": True,
                "fontSize": 22,
                "fontWeight": "bold",
                "color": "#0F172A",
                "offsetCenter": [0, "20%"],
                "formatter": "{value}",
            },
            "data": [{"value": round(value, 2), "name": title}],
            "title": {"fontSize": 11, "color": "#64748B", "offsetCenter": [0, "45%"]},
        }],
    }


def radar_chart(category_names: List[str], indicators: List[dict], series_data: List[dict]) -> dict:
    """Compares several categories across multiple numeric metrics at once —
    e.g. Top 5 categories across Revenue, Units, Rating simultaneously.
    indicators: [{"name": "Revenue", "max": 1000}, ...]
    series_data: [{"name": "Electronics", "value": [820, 340, 4.2]}, ...]
    """
    palette = ["#0D9488", "#2563EB", "#D97706", "#7C3AED", "#E11D48"]
    for i, d in enumerate(series_data):
        d["itemStyle"] = {"color": palette[i % len(palette)]}
        d["lineStyle"] = {"color": palette[i % len(palette)]}
        d["areaStyle"] = {"color": palette[i % len(palette)], "opacity": 0.08}
    return {
        "tooltip": {},
        "legend": {"bottom": 0, "data": category_names, "textStyle": {"fontSize": 10}},
        "radar": {
            "indicator": indicators,
            "radius": "60%",
            "axisName": {"fontSize": 10, "color": "#64748B"},
        },
        "series": [{"type": "radar", "data": series_data}],
    }


def funnel_chart(labels: List[str], values: List[float]) -> dict:
    """Ranked funnel — good for showing a category breakdown as a
    top-to-bottom ranking (PowerBI-style funnel visual)."""
    palette = ["#0D9488", "#14B8A6", "#2DD4BF", "#5EEAD4", "#99F6E4", "#CCFBF1"]
    data = sorted(
        [{"value": v, "name": n} for n, v in zip(labels, values)],
        key=lambda d: d["value"], reverse=True,
    )
    for i, d in enumerate(data):
        d["itemStyle"] = {"color": palette[i % len(palette)]}
    return {
        "tooltip": {"trigger": "item"},
        "series": [{
            "type": "funnel",
            "left": "10%",
            "width": "80%",
            "sort": "descending",
            "gap": 3,
            "label": {"show": True, "position": "inside", "color": "#fff", "fontSize": 11},
            "data": data,
        }],
    }
