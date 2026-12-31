# The star schema, exported from the database

Written by `scripts/export_star.py`, which reads the same Postgres tables the dashboard reads:

    DATABASE_URL=... python scripts/export_star.py            # writes data/star/
    DATABASE_URL=... python scripts/export_star.py /tmp/star  # somewhere else

| file | grain | keys |
| --- | --- | --- |
| `fact_store_month.csv` | one store, one month | `store_id` → `dim_store`, `date_key` → `dim_date`; carries sales, customers, open days, promo days and the two ratios a manager judges by (`sales_per_open_day`, `sales_per_customer`) |
| `fact_promo_effect.csv` | one store type, promo on or off | `store_type` → `dim_store` |
| `dim_store.csv` | one store | `store_id`, with type, assortment, competition distance and the promo history |
| `dim_date.csv` | one month (`YYYY-MM`) | `date_key`, with its year and month number |

In Power BI: `fact_store_month[store_id]` → `dim_store`, `fact_store_month[date_key]` →
`dim_date`. Sales against target per branch, the promo uplift and the open-day normalisation are
then one pivot, which is what the dashboard does with SQL.

Counts from the published Rossmann cube, not a sample: 34,565 store-month facts over 31 months,
1,115 stores, and 8 promo-effect rows.
