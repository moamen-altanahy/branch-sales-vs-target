# Architecture — Branch sales vs target

**What it is.** A monthly review of 1,115 real German drugstores (Rossmann Store Sales, 1,017,209 daily sales
records, 2013-01-01 to 2015-07-31, EUR 5,873,180,623 in total). The dataset has actual sales only and no
targets, so the target is a rule the reader can change: same month last year × (1 + growth%), with a per-branch
override. Actual numbers are real; the target is an assumption and the page says so.

**Live dashboard.** https://moamen-altanahy.github.io/branch-sales-vs-target/ ·
**Code.** https://github.com/moamen-altanahy/branch-sales-vs-target

## Components

| Layer | Technology | Why |
| --- | --- | --- |
| Pipeline | `pipeline.py` (pandas) | turns 1.0 M daily rows into a month × store cube, once, reproducibly |
| Dataset artifact | `data/cube.json` (and a copy under `docs/data/`) | 1,115 stores × 31 months is small enough to ship with the page |
| API | FastAPI (`app/main.py`) with `app/aggregates.py`, `app/targets.py`, `app/audit.py`, `app/hardening.py`, `app/observability.py`, `app/status_page.py` | the same cube over HTTP, plus target overrides and the audit log |
| Writable state | Postgres through `psycopg` when `DATABASE_URL` is set | overrides and audit rows need somewhere durable |
| Frontend | static page under `docs/` (Arabic/English, phone-first) | one deploy on GitHub Pages, no build step |
| Hosting | GitHub Pages for the page, a Python runtime for `api/index.py` | the dashboard is the product |

## The target rule

```
target(month, branch) = actual(same month, previous year) × (1 + growth%)
                       or the branch's manual override, when one is set
attainment            = actual / target × 100
status                = hit (100%+), near (90-100%), missed (<90%), closed (no sales in the month)
```

A month with no previous-year base has no rule target instead of a zero or a guess. Example from the data:
June 2015 at 5% growth, actual EUR 207.4M against a rule target of EUR 199.5M — 103.9% attainment, 873 of
1,114 branches hit.

## Data model

The dataset is a pipeline artifact, not a table: `pipeline.py` writes `data/cube.json` with one row per store
per month. Writable state lives in Postgres when `DATABASE_URL` is set:

| Table | Carries |
| --- | --- |
| `target_overrides` | a branch and month with a manual target |
| `audit_log` | who set an override, with the request id |

Invariants: the cube total equals the raw file total to the euro; open days never exceed the days in the month;
no negative values; a month with no prior-year base has no rule target.

## Routes

- `GET /` the page, `GET /api/health`, `GET /api/ops/status`, `GET /status`, `GET /demo`
- `GET /api/months`, `GET /api/review`, `GET /api/trend`, `GET /api/trend.csv`, `GET /api/branches.csv`
- `GET /api/targets`, `POST /api/targets`, `GET /api/audit`

## Where the numbers on the status page come from

`.github/workflows/ci.yml` runs the pipeline tests and the API tests with coverage, runs `tests/e2e.py`
against the started app, then the load test, and writes `status.json`, which `app/status_page.py` renders.

One number in the committed file cannot be quoted as a result: the load block records 200 requests and 200
errors in the same run (run 50415373409), so its 27 ms p95 describes a run where every request failed. The
file needs a clean run before the response-time figure means anything.

## Known limits

- No database restore drill: the dataset is a generated file, not a table.
- The target is a rule, not company data; the page states that in both languages.
- Per-branch overrides saved in the browser do not sync; saved through the API they need `DATABASE_URL`.
- The load-test numbers in the committed `status.json` are from a run that recorded an error on every request,
  so they are not a performance claim.
