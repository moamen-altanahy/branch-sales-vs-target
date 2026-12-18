"""Branch sales, served from Postgres.

The store list (store.csv), the monthly sales/customer/open/promo cube and the
daily-derived promo effect are tables here.  The dashboard's figures - the
review, the target rule, the trend - are computed from those rows; data/cube.json
is only the seed.
"""
import csv
import json
import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "store.csv")
CUBE = os.path.join(ROOT, "data", "cube.json")

TABLES = ("branch_store", "branch_month", "branch_promo_effect", "branch_raw")

DDL = (
    """CREATE TABLE IF NOT EXISTS branch_store (
        id INTEGER PRIMARY KEY,
        store_type TEXT NOT NULL,
        assortment TEXT NOT NULL,
        competition_distance INTEGER,
        promo2 INTEGER NOT NULL,
        promo2_since_week INTEGER,
        promo2_since_year INTEGER,
        promo_interval TEXT)""",
    """CREATE TABLE IF NOT EXISTS branch_month (
        store_id INTEGER NOT NULL REFERENCES branch_store(id),
        month TEXT NOT NULL,
        sales BIGINT NOT NULL,
        customers BIGINT NOT NULL,
        open_days INTEGER NOT NULL,
        promo_days INTEGER NOT NULL,
        PRIMARY KEY (store_id, month))""",
    """CREATE TABLE IF NOT EXISTS branch_promo_effect (
        store_type TEXT NOT NULL,
        promo INTEGER NOT NULL,
        mean_sales NUMERIC(10,1) NOT NULL,
        PRIMARY KEY (store_type, promo))""",
    """CREATE TABLE IF NOT EXISTS branch_raw (
        key TEXT PRIMARY KEY,
        value JSONB NOT NULL)""",
)

_ready = False


def enabled():
    return os.environ.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://"))


def _connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10)


def _retry(fn, attempts=3):
    import psycopg
    last = None
    for i in range(attempts):
        try:
            return fn()
        except psycopg.OperationalError as exc:
            last = exc
            time.sleep(0.7 * (i + 1))
    raise last


def init():
    global _ready
    if _ready:
        return

    def run():
        con = _connect()
        try:
            for stmt in DDL:
                con.execute(stmt)
            con.commit()
        finally:
            con.close()

    _retry(run)
    _ready = True


def is_seeded():
    init()

    def run():
        con = _connect()
        try:
            return con.execute("SELECT count(*)::int AS n FROM branch_store").fetchone()["n"] > 0
        finally:
            con.close()

    return _retry(run)


def _int_or_none(value):
    value = (value or "").strip()
    return int(float(value)) if value else None


def _build_rows():
    cube = json.load(open(CUBE, encoding="utf-8"))
    months = cube["months"]

    stores = []
    with open(CSV_PATH, newline="", encoding="utf-8") as fh:
        for raw in csv.DictReader(fh):
            stores.append((int(raw["Store"]), raw["StoreType"], raw["Assortment"],
                           _int_or_none(raw["CompetitionDistance"]), int(raw["Promo2"]),
                           _int_or_none(raw["Promo2SinceWeek"]), _int_or_none(raw["Promo2SinceYear"]),
                           raw["PromoInterval"] or None))

    monthly = []
    for st in cube["stores"]:
        for i, month in enumerate(months):
            monthly.append((st["id"], month, st["s"][i], st["c"][i], st["o"][i], st["p"][i]))

    promo = [(t, 0, v["no_promo"]) for t, v in cube["promo_effect"].items()]
    promo += [(t, 1, v["promo"]) for t, v in cube["promo_effect"].items()]

    return {"stores": stores, "monthly": monthly, "promo": promo, "raw": cube["raw"]}


def _seed_into(con, rows):
    with con.cursor() as cur:
        cur.execute("TRUNCATE " + ", ".join(TABLES))
        cur.executemany("INSERT INTO branch_store (id, store_type, assortment, competition_distance, promo2, "
                        "promo2_since_week, promo2_since_year, promo_interval) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                        rows["stores"])
        cur.executemany("INSERT INTO branch_month (store_id, month, sales, customers, open_days, promo_days) "
                        "VALUES (%s,%s,%s,%s,%s,%s)", rows["monthly"])
        cur.executemany("INSERT INTO branch_promo_effect (store_type, promo, mean_sales) VALUES (%s,%s,%s)",
                        rows["promo"])
        cur.executemany("INSERT INTO branch_raw (key, value) VALUES (%s, %s::jsonb)",
                        [(k, json.dumps(v)) for k, v in rows["raw"].items()])


def seed():
    init()
    rows = _build_rows()

    def run():
        con = _connect()
        try:
            _seed_into(con, rows)
            con.commit()
        finally:
            con.close()

    _retry(run)
    return {k: len(v) for k, v in rows.items() if isinstance(v, list)}


def ensure_seeded():
    if is_seeded():
        return False
    rows = _build_rows()

    def run():
        con = _connect()
        try:
            con.execute("SELECT pg_advisory_lock(%s)", (918273647,))
            try:
                if con.execute("SELECT count(*)::int AS n FROM branch_store").fetchone()["n"]:
                    return False
                _seed_into(con, rows)
                con.commit()
                return True
            finally:
                con.execute("SELECT pg_advisory_unlock(%s)", (918273647,))
                con.commit()
        finally:
            con.close()

    return _retry(run)


def _rows(con, sql, args=None):
    with con.cursor() as cur:
        cur.execute(sql, args or ())
        return cur.fetchall()


def load():
    """The cube the dashboard uses, assembled by SQL."""
    init()

    def run():
        con = _connect()
        try:
            return _build(con)
        finally:
            con.close()

    return _retry(run)


def _build(con):
    months = [r["month"] for r in _rows(con, "SELECT DISTINCT month FROM branch_month ORDER BY month")]
    stores = {}
    for r in _rows(con, "SELECT * FROM branch_store ORDER BY id"):
        stores[r["id"]] = {"id": r["id"], "type": r["store_type"], "assort": r["assortment"],
                           "comp": r["competition_distance"], "promo2": r["promo2"],
                           "s": [0] * len(months), "c": [0] * len(months),
                           "o": [0] * len(months), "p": [0] * len(months)}
    index = {m: i for i, m in enumerate(months)}
    for r in _rows(con, "SELECT store_id, month, sales, customers, open_days, promo_days FROM branch_month"):
        st = stores[r["store_id"]]
        i = index[r["month"]]
        st["s"][i] = r["sales"]
        st["c"][i] = r["customers"]
        st["o"][i] = r["open_days"]
        st["p"][i] = r["promo_days"]

    effect = {}
    for r in _rows(con, "SELECT store_type, promo, mean_sales FROM branch_promo_effect"):
        effect.setdefault(r["store_type"], {})["promo" if r["promo"] else "no_promo"] = float(r["mean_sales"])

    raw = {r["key"]: r["value"] for r in _rows(con, "SELECT key, value FROM branch_raw")}

    return {"months": months, "stores": [stores[k] for k in sorted(stores)], "promo_effect": effect, "raw": raw}
