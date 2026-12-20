# Runbook — Branch sales vs target

## 1. Check the service

```bash
curl -s <api>/api/health | jq .
curl -s <api>/api/ops/status | jq '.tests, .load'
```

The dashboard is static: if the page loads, the cube is in it. The API serves the same cube over HTTP and
stores target overrides.

## 2. Run the pipeline and the dashboard locally

```bash
pip install -r requirements-pipeline.txt
# train.csv: Kaggle "Rossmann Store Sales" (needs a login), or the public mirror:
curl -L -o train.csv https://huggingface.co/datasets/AiiN-aini/rossmann-store-sales/resolve/main/train.csv
python pipeline.py                        # writes data/cube.json and docs/data/cube.json
cd docs && python -m http.server          # http://localhost:8000
```

## 3. Environment

| Variable | Meaning |
| --- | --- |
| `DATABASE_URL` | Postgres for target overrides and the audit log; unset means those routes refuse |
| `APP_VERSION` | reported on `/api/health` |
| `RATE_LIMIT` | request budget, raised in CI |

## 4. Tests, the way CI runs them

```bash
python pipeline.py
python -m unittest tests.test_branch -v    # the 10 pipeline tests
python -m unittest discover -s tests       # aggregate and API tests
python tests/e2e.py                        # end-to-end against a running app
node scripts/load-test.mjs                 # load run; check the error count, not only the p95
```

## 5. Deploy

The page is published to GitHub Pages from `docs/`; the API deploys `api/index.py`. Re-run `pipeline.py`
before a deploy that changes the data, or the page keeps the old cube.

## 6. Rollback

Revert the commit and push; Pages republishes and the API redeploys. The cube is in the repo, so rolling back
the commit rolls back the numbers on the page too.

## 7. Data refresh

`train.csv` is the Rossmann file (1,017,209 daily rows, 1,115 stores). `pipeline.py` rebuilds the cube; the
tests check the cube against the raw file, so a re-run that changes a total fails the build instead of shipping.

## 8. When something looks wrong

1. Open the status page for the last run link and the test count.
2. If a month looks wrong, run `python -m unittest tests.test_branch -v`; the reconciliation test compares the
   cube to the raw file.
3. If an override is missing, check `DATABASE_URL` on the API host.
4. `GET /api/audit` lists the override writes with their request ids.
5. If the load numbers look good, check the error count in the same block: the committed run recorded 200
   errors in 200 requests, and a p95 from a failing run means nothing.

| Symptom | Likely cause | What to do |
| --- | --- | --- |
| Page shows old numbers | `pipeline.py` was not re-run before the deploy | re-run it, commit the cube |
| Attainment looks impossible | the growth rate or an override is out of range | they are inputs; check them first |
| A month has no target | no previous-year base for it | expected by the rule |
| Override save fails | `DATABASE_URL` unset | set it, or use the device-local override |
| Load test p95 looks great but the page is slow | the run recorded errors | fix the run before quoting the number |
