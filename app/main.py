"""Live API: branch sales vs target (Rossmann store sales)."""
import csv
import io
import json
import os

from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse, Response

from pydantic import BaseModel

from . import aggregates
from . import targets
from . import audit
from . import errors
from . import demo_page
from . import limits
from . import hardening
from . import observability as obs
from . import status_page as status_page_mod
from .ui import PAGE

_PAYLOAD = {"data": None}


def payload():
    """The cube the dashboard uses, read from Postgres; nothing comes from a file here."""
    if _PAYLOAD["data"] is None:
        if not aggregates.enabled():
            raise HTTPException(503, "database not configured")
        aggregates.ensure_seeded()
        _PAYLOAD["data"] = aggregates.load()
    return _PAYLOAD["data"]


def months_list():
    return payload()["months"]


def stores_list():
    return payload()["stores"]

app = FastAPI(title="Branch vs Target", docs_url="/docs", redoc_url=None)

_WRITE_LIMITER = hardening.WindowLimiter(limit=20, window_seconds=3600)
hardening.install(app)
app.add_middleware(obs.AccessLog)


def pick_section(data, section):
    """?section= returns one part of the summary instead of the whole payload."""
    if not section:
        return data
    if section not in data:
        from fastapi import HTTPException
        raise HTTPException(400, "unknown section; available: " + ", ".join(sorted(data)))
    return {section: data[section]}


def compute(month, growth, overrides=None):
    MONTHS = months_list()
    if month not in MONTHS:
        month = MONTHS[-2]
    idx = MONTHS.index(month)
    g = growth / 100.0
    has_base = idx >= 12
    rows = []
    for st in stores_list():
        actual = st["s"][idx]
        custom = overrides.get(st["id"]) if overrides else None
        target = custom if custom is not None else (st["s"][idx - 12] * (1 + g) if has_base else None)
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
                     "status": status, "custom": custom is not None})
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


def target_months():
    return months_list()[12:]


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE.replace("{months}", "".join("<option>%s</option>" % m for m in target_months()))


def _db_check():
    """The one dependency this deployment has: the database behind the visitor features."""
    if not targets.enabled():
        raise RuntimeError("DATABASE_URL is not set")
    targets.init()
    aggregates.ensure_seeded()


def _health_facts():
    try:
        data = payload()
        return {("stores", len(data["stores"])), ("months", len(data["months"]))}
    except Exception:
        return {("stores", None)}


@app.get("/api/health")
def health():
    body, code = obs.health_answer("branch-vs-target", _db_check, _health_facts())
    return JSONResponse(body, status_code=code)


@app.get("/api/ops/status")
def ops_status():
    return obs.status_answer("branch-vs-target", _db_check)


CORS_ORIGIN = "https://moamen-altanahy.github.io"


@app.get("/status.json")
def status_json():
    """The same numbers the status page shows, as JSON.

    The portfolio reads this at request time, so the numbers cannot drift from the run that
    produced them. It is public and carries no secret; the browser only needs the origin allowed.
    """
    # No database call here on purpose: this file is read on every portfolio page view, and its
    # numbers are the CI record committed in status.json, not a live query. A reader who wants the
    # live check can ask /api/health, which is where it belongs.
    record = obs.ci_status()
    # The record itself at the top level, so a reader that opens this URL finds coverage, load and
    # staging where the file puts them instead of behind an extra key. "ci" stays as the same
    # object for anything already reading it that way.
    body = dict(record)
    body["app"] = "branch-vs-target"
    body["ci"] = record
    body["live"] = {"note": "served from the committed CI record; /api/health runs the live check"}
    return JSONResponse(body, headers={"Access-Control-Allow-Origin": CORS_ORIGIN, "Vary": "Origin"})



def _scalar(sql: str):
    """One number out of the database, for the status page's evidence rows."""
    with __import__("psycopg").connect(os.environ["DATABASE_URL"]) as conn:
        row = conn.execute(sql).fetchone()
    return int(row[0]) if row else None


class ErrorReport(BaseModel):
    message: str | None = None
    stack: str | None = None
    url: str | None = None
    requestId: str | None = None


@app.get("/api/errors/summary")
def errors_summary():
    """How many errors arrived in the last day, read from the database."""
    try:
        return {"count": errors.count_24h()}
    except Exception:  # noqa: BLE001 - the answer says the count is unavailable
        return {"count": None}


@app.post("/api/errors")
def report_error(body: ErrorReport, request: Request):
    """A browser error report. Stored in this project's own database, not a third party."""
    if not body.message:
        raise HTTPException(400, "message is required")
    try:
        errors.record(body.message, body.stack, body.url, request.headers.get("user-agent"), body.requestId)
    except Exception:  # noqa: BLE001 - a failed report must not fail the page that sent it
        return JSONResponse({"stored": False}, status_code=202)
    return JSONResponse({"stored": True}, status_code=202)

@app.get("/api/limits")
def api_limits():
    """The limits the app enforces: from the database when it is seeded, from configuration otherwise."""
    return limits.all()


STATUS_CFG = {
    "name_en": "Branch Sales vs Target",
    "name_ar": "مبيعات الفروع مقابل المستهدف",
    "repo": "https://github.com/moamen-altanahy/branch-sales-vs-target",
    "live": "https://branch-sales-vs-target.vercel.app",
    "staging": os.environ.get("STAGING_URL", ""),
    "data_path": "/api/review",
    "cache_text": "cache: the aggregate payload is loaded once per process and reused by every request",
    "audit_text": "admin key on the targets write route, write rate limit",
    "index_query": lambda: _scalar("select count(*) from pg_indexes where schemaname = 'public'"),
    "errors_query": lambda: errors.count_24h(),
    "db_check": _db_check,
    "seed_query": lambda: __import__("psycopg").connect(os.environ["DATABASE_URL"]).execute(
        "select (select count(*) from branch_targets)::int + (select count(*) from branch_month)::int").fetchone()[0],
}


@app.get("/status", response_class=HTMLResponse)
def status_page():
    return HTMLResponse(status_page_mod.render(STATUS_CFG))


@app.get("/demo", response_class=HTMLResponse)
def demo_page_route():
    return HTMLResponse(demo_page.render(STATUS_CFG))


@app.get("/demo/video")
def demo_video():
    """The walkthrough recording that lives in this repo, served by the app itself.

    The deployment's static output is not served, so the app has to answer the route; the file is
    put in the build by includeFiles in vercel.json.
    """
    from pathlib import Path

    from fastapi.responses import FileResponse

    recording = Path(__file__).resolve().parents[1] / "docs" / "walkthrough-video.mp4"
    if not recording.exists():
        raise HTTPException(status_code=404, detail="the recording is not in this build")
    return FileResponse(str(recording), media_type="video/mp4",
                        headers={"Cache-Control": "public, max-age=300"})


@app.get("/api/months")
def months():
    return {"months": months_list()[12:]}


def _overrides(month):
    if not targets.enabled():
        return {}
    try:
        return targets.for_month(month)
    except Exception:
        return {}


@app.get("/api/review")
def review(month: str = Query(default="2015-06"), growth: float = Query(default=5.0)):
    m = month if month in months_list() else months_list()[-2]
    kpi, branches = compute(m, growth, _overrides(m))
    return {"kpi": kpi, "branches": branches}


def store_ids():
    return {st["id"] for st in stores_list()}


class TargetIn(BaseModel):
    store_id: int
    month: str
    target: float


@app.get("/api/audit")
def get_audit(request: Request):
    if not audit.is_admin(request):
        raise HTTPException(401, "audit log is admin only (X-Admin-Key)")
    return {"entries": audit.entries()}


@app.get("/api/targets")
def get_targets(month: str = Query(default="")):
    if not targets.enabled():
        raise HTTPException(503, "database not configured")
    if month:
        if month not in months_list():
            raise HTTPException(400, "unknown month")
        return {"targets": [{"store_id": k, "month": month, "target": v} for k, v in sorted(_overrides(month).items())]}
    return {"targets": targets.list_targets()}


@app.post("/api/targets", status_code=201)
def post_target(t: TargetIn, request: Request):
    allowed, retry = _WRITE_LIMITER.allow(hardening.client_ip(request))
    if not allowed:
        raise HTTPException(429, "Too many writes from this address; try again in %d seconds" % retry,
                            headers={"Retry-After": str(retry),
                                     "X-RateLimit-Limit": str(_WRITE_LIMITER.limit),
                                     "X-RateLimit-Remaining": "0"})
    # The form is public so a visitor can try it, but a deployment that has an admin key configured
    # refuses a change without it. Set ADMIN_KEY and the same form becomes owner-only, with no code
    # change; the audit row below records who changed what either way.
    if audit.admin_configured() and not audit.is_admin(request):
        raise HTTPException(401, "changing a target needs the admin key (X-Admin-Key)")
    if not targets.enabled():
        raise HTTPException(503, "database not configured")
    if t.store_id not in store_ids():
        raise HTTPException(400, "unknown branch")
    if t.month not in target_months():
        raise HTTPException(400, "unknown month")
    if not (t.target > 0) or t.target > 50000000:
        raise HTTPException(400, "target out of range")
    row = targets.set_target(t.store_id, t.month, round(t.target, 2))
    if row is None:
        raise HTTPException(429, "target limit reached")
    audit.record(request, "update", "target", "{}-{}".format(t.store_id, t.month), {"target": round(t.target, 2)})
    return row


@app.get("/api/branches.csv")
def branches_csv(month: str = Query(default="2015-06"), growth: float = Query(default=5.0)):
    kpi, branches = compute(month, growth)
    return _csv("branches.csv", ["store_id", "type", "actual", "target", "variance", "attainment", "status"],
                [[b["id"], b["type"], b["actual"], b["target"], b["variance"], b["attainment"], b["status"]] for b in branches])


@app.get("/api/trend")
def trend(growth: float = Query(default=5.0)):
    MONTHS = months_list()
    STORES = stores_list()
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

@app.get("/dashboard")
def dashboard_page():
    """The analytics dashboard: its own route and its own file, so the review page is untouched."""
    from fastapi.responses import HTMLResponse

    from . import dashboard as dash

    return HTMLResponse(dash.PAGE, headers={"Cache-Control": "public, max-age=60"})


@app.get("/api/dash/data")
def dash_data(month: str = Query(default="2015-06"), growth: float = Query(default=5.0)):
    from . import dashboard as dash

    return dash.data(month, growth)


@app.get("/api/dash/branch")
def dash_branch(id: int = Query(default=1), month: str = Query(default="2015-06")):
    from . import dashboard as dash

    return dash.branch_history(id, month)
