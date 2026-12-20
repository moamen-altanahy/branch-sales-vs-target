# Technical decisions — Branch sales vs target

Format: what was chosen, what was rejected, why, and what it costs. The file that carries each decision is
named so the reader can check it.

## D-001 — The target is a visible rule, not an invented column

**Chosen.** `target = same month last year × (1 + growth%)`, growth is a slider, and any branch target can be
overridden by hand. The page says in Arabic and English that the dataset has no targets.
**Rejected.** Shipping a target column as if Rossmann had published one.
**Why.** The actual numbers are real and verifiable; a fabricated target column would make the whole dashboard
a fiction that looks authoritative.
**Cost.** The reader has to choose a growth rate before the review means anything, and attainment is relative
to that choice.

## D-002 — One cube, computed once by the pipeline

**Chosen.** `pipeline.py` reduces 1,017,209 daily rows to `data/cube.json` (1,115 stores × 31 months); the page
and the API both read it.
**Rejected.** Querying a database per view, or shipping the raw daily file.
**Why.** The review asks monthly questions; a month-by-store cube answers all of them, and a static page can
carry it without a server.
**Cost.** A new month or store means re-running the pipeline and redeploying.

## D-003 — The cube must reconcile with the raw file

**Chosen.** A test asserts the cube total equals the raw file total to the euro, that open days never exceed
the days in the month, that no value is negative, and recomputes three stores' June 2014 sales from the CSV.
**Rejected.** Trusting the aggregation because it is short.
**Why.** An aggregation is where a silent double count lives; the reconciliation is the only thing that catches
it.
**Cost.** Every change to the pipeline has to keep the raw file around for the test.

## D-004 — Overrides are rows with an audit trail

**Chosen.** `POST /api/targets` writes an override for a branch and month plus an `audit_log` row with the actor
and the request id; `GET /api/targets` lists them.
**Rejected.** Editing the cube file.
**Why.** An override is a management decision; it needs an author and a time and must not be confused with data.
**Cost.** Overrides only apply where the API is reachable and `DATABASE_URL` is set; the device-local override
is a convenience, not a record.

## D-005 — Postgres only for what is written

**Chosen.** Overrides and audit rows go to Postgres through `psycopg` when `DATABASE_URL` is set.
**Rejected.** A file on disk, which does not survive a redeploy on a serverless host.
**Why.** Writes need somewhere durable; reads do not need a database at all.
**Cost.** Two storage paths, and the API is only fully functional with the variable set.

## D-006 — Numbers on the status page come from the run

**Chosen.** `status.json` is written from the test, e2e and load outputs and rendered by `app/status_page.py`.
**Rejected.** Numbers typed into the page.
**Why.** The page has to describe the code that is deployed.
**Cost.** CI needs write permission, and the current committed file records 200 errors in a 200-request load
run, which is exactly the defect a generated file is meant to expose rather than hide.

## Limits of the free tier

- No dataset table, so no restore drill.
- No staging deployment with its own database.
- The committed load numbers come from a failing run and are not a performance claim.
