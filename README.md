# Branch sales vs target: monthly review of 1,115 real stores

**Live dashboard:** https://branch-sales-vs-target.vercel.app (Arabic / English, works on a phone) — served by the API over PostgreSQL.

**Static copy (fallback only):** https://moamen-altanahy.github.io/branch-sales-vs-target/ reads the published cube file, so it can drift from the database.

Real data: **Rossmann Store Sales**, 1,017,209 daily sales records for 1,115 drugstores in Germany, 2013-01-01 to 2015-07-31 (total EUR 5,873,180,623).

**Important: the dataset has actual sales only, no targets.** The dashboard sets the target with a rule you can change: `target = same month last year x (1 + growth%)`, growth is a slider, and any single branch target can be overridden by hand (saved on the device). Nothing about the targets is presented as real company data.

Example, June 2015 at 5% growth: actual EUR 207.4M against a rule target of EUR 199.5M = 103.9% attainment, 873 of 1,114 branches hit.

## What it does
- **Review:** month and store-type filters, growth slider. KPIs, distribution of branches by attainment band, attainment by store type, 10 weakest and 10 strongest branches.
- **Branches:** every branch with actual, target, variance, attainment and status (Hit 100%+, Near 90-100%, Missed below 90%, Closed). Sort, search, CSV export. Tap a branch to override its target.
- **Trend:** total actual vs target for every month from Jan 2014, and monthly attainment.
- **Promotions:** average sales per open day with and without a promotion, by store type (correlation, not proof of cause).

## Run it
```bash
pip install -r requirements-pipeline.txt
# train.csv: Kaggle "Rossmann Store Sales" (needs a Kaggle login), or the public mirror:
curl -L -o train.csv https://huggingface.co/datasets/AiiN-aini/rossmann-store-sales/resolve/main/train.csv
python pipeline.py                          # writes data/cube.json and docs/data/cube.json
python -m unittest tests.test_branch -v     # 10 tests
cd docs && python -m http.server            # http://localhost:8000
```

## Tests
Cube has 1,115 stores x 31 months, its total equals the raw file total to the euro, no negative values, open days never exceed days in the month, the target rule (prior year x growth, none when there is no prior-year base, negative growth lowers the target), and a recompute of three stores' June 2014 sales straight from the raw CSV.

## Data
Rossmann Store Sales, Kaggle competition data: https://www.kaggle.com/c/rossmann-store-sales (store.csv is included here).

---

# بالعربي
مراجعة شهرية لمبيعات 1,115 فرع حقيقي (Rossmann، ألمانيا). **الداتا فيها المبيعات الفعلية بس، مفيهاش مستهدفات.** المستهدف قاعدة تقدر تغيرها: مبيعات نفس الشهر السنة اللي فاتت × (1 + النمو)، وتقدر تعدل مستهدف أي فرع بإيدك. الأرقام الفعلية حقيقية 100%، والمستهدف افتراض مكتوب إنه افتراض.

## Live API
The live app (FastAPI on Vercel, `requirements.txt`) serves the numbers `pipeline.py` writes, with CSV downloads under `/api/*.csv` and docs at `/docs`.
