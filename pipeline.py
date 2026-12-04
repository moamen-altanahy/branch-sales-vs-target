"""Rossmann store sales -> monthly branch (store) cube for the Branch Sales vs Target review.
Source: Rossmann Store Sales (Kaggle competition data, 1,115 drugstores in Germany, 2013-01-01 to 2015-07-31).
The data has actuals only. Targets are a transparent rule applied in the dashboard:
target(store, month) = actual(store, same month last year) x (1 + growth%), growth editable, store targets overridable."""
import json, sys
import pandas as pd

TRAIN = sys.argv[1] if len(sys.argv) > 1 else "train.csv"
STORE = sys.argv[2] if len(sys.argv) > 2 else "store.csv"

def build(train, store):
    t = pd.read_csv(train, dtype={"StateHoliday": str}, parse_dates=["Date"])
    s = pd.read_csv(store)
    t["m"] = t.Date.dt.strftime("%Y-%m")
    months = sorted(t.m.unique())
    g = t.groupby(["Store", "m"]).agg(sales=("Sales", "sum"), cust=("Customers", "sum"), open=("Open", "sum"), promo=("Promo", "sum"))
    stores = []
    for sid, row in s.set_index("Store").iterrows():
        d = g.loc[sid].reindex(months).fillna(0) if sid in g.index.get_level_values(0) else None
        stores.append({"id": int(sid), "type": row.StoreType, "assort": row.Assortment,
            "comp": None if pd.isna(row.CompetitionDistance) else int(row.CompetitionDistance), "promo2": int(row.Promo2),
            "s": [int(x) for x in d.sales], "c": [int(x) for x in d.cust], "o": [int(x) for x in d.open], "p": [int(x) for x in d.promo]})
    op = t[t.Open == 1]
    promo = op.merge(s[["Store", "StoreType"]], on="Store").groupby(["StoreType", "Promo"]).Sales.mean().unstack()
    return {"months": months, "stores": stores,
            "promo_effect": {k: {"no_promo": round(float(r[0]), 1), "promo": round(float(r[1]), 1)} for k, r in promo.iterrows()},
            "raw": {"rows": int(len(t)), "total_sales": int(t.Sales.sum()), "stores": int(t.Store.nunique()), "date_from": str(t.Date.min().date()), "date_to": str(t.Date.max().date()),
                    "closed_day_rows": int((t.Open == 0).sum())}}

def attainment(actual, prior, growth):
    """Same rule the dashboard uses. Returns None when there is no prior-year base."""
    if not prior: return None
    target = prior * (1 + growth)
    return {"target": target, "variance": actual - target, "pct": actual / target}

if __name__ == "__main__":
    out = build(TRAIN, STORE)
    for p in ("data/cube.json", "docs/data/cube.json"): json.dump(out, open(p, "w"), separators=(",", ":"))
    print(out["raw"], len(out["stores"]), out["months"][0], out["months"][-1], out["promo_effect"])
