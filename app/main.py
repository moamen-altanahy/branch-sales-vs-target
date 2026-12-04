"""Live API: branch sales vs target (Rossmann store sales)."""
import csv
import io
import json
import os

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, Response

from .ui import PAGE

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "cube.json")
with open(DATA, encoding="utf-8") as fh:
    C = json.load(fh)
MONTHS = C["months"]
STORES = C["stores"]

app = FastAPI(title="Branch vs Target", docs_url="/docs", redoc_url=None)


def compute(month, growth):
    if month not in MONTHS:
        month = MONTHS[-2]
    idx = MONTHS.index(month)
    g = growth / 100.0
    has_base = idx >= 12
    rows = []
    for st in STORES:
        actual = st["s"][idx]
        target = st["s"][idx - 12] * (1 + g) if has_base else None
        if not has_base or not target:
            status = "no_baseline"
            att = None
        elif actual <= 0:
            status = "closed"
            att = 0.0
        else:
            att = actual / target if target else None
            status = "hit" if att >= 1 else ("near" if att >= 0.9 else "missed")
        rows.append({"id": st["id"], "type": st["type"], "actual": round(actual, 2),
                     "target": round(target, 2) if target is not None else None,
                     "variance": round(actual - target, 2) if target is not None else None,
                     "attainment": round(att, 4) if att is not None else None,
                     "status": status})
    with_base = [r for r in rows if r["target"]]
    actual_t = sum(r["actual"] for r in with_base)
    target_t = sum(r["target"] for r in with_base)
    kpi = {"month": month, "growth": growth, "n": len(rows),
           "actual": round(actual_t, 2), "target": round(target_t, 2),
           "attainment": round(actual_t / target_t, 4) if target_t else None,
           "hit": sum(1 for r in rows if r["status"] == "hit"),
           "near": sum(1 for r in rows if r["status"] == "near"),
           "missed": sum(1 for r in rows if r["status"] == "missed"),
           "closed": sum(1 for r in rows if r["status"] == "closed")}
    ranked = sorted([r for r in rows if r["attainment"] is not None], key=lambda r: r["attainment"])
    return kpi, ranked + [r for r in rows if r["attainment"] is None]


def _csv(name, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=" + name})


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE


@app.get("/api/health")
def health():
    return {"ok": True, "stores": len(STORES), "months": len(MONTHS), "dataset": "Rossmann Store Sales"}


@app.get("/api/months")
def months():
    return {"months": MONTHS[12:]}


@app.get("/api/review")
def review(month: str = Query(default="2015-06"), growth: float = Query(default=5.0)):
    kpi, branches = compute(month, growth)
    return {"kpi": kpi, "branches": branches}


@app.get("/api/branches.csv")
def branches_csv(month: str = Query(default="2015-06"), growth: float = Query(default=5.0)):
    kpi, branches = compute(month, growth)
    return _csv("branches.csv", ["store_id", "type", "actual", "target", "variance", "attainment", "status"],
                [[b["id"], b["type"], b["actual"], b["target"], b["variance"], b["attainment"], b["status"]] for b in branches])


@app.get("/api/trend")
def trend(growth: float = Query(default=5.0)):
    out = []
    for i in range(12, len(MONTHS)):
        actual_t = sum(st["s"][i] for st in STORES)
        target_t = sum(st["s"][i - 12] for st in STORES) * (1 + growth / 100.0)
        out.append({"month": MONTHS[i], "actual": round(actual_t, 2), "target": round(target_t, 2),
                    "attainment": round(actual_t / target_t, 4) if target_t else None})
    return {"trend": out}


@app.get("/api/trend.csv")
def trend_csv(growth: float = Query(default=5.0)):
    t = trend(growth)["trend"]
    return _csv("trend.csv", ["month", "actual", "target", "attainment"],
                [[r["month"], r["actual"], r["target"], r["attainment"]] for r in t])
