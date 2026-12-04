"""Branch targets saved in Postgres: a visitor can pin a target for one branch and month."""
import os
import time

TABLE = "branch_targets"
ROW_CAP = 2000

_ready = False


def _connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10)


def _retry(fn, attempts=3):
    """The database sleeps when idle; retry the first cold connection instead of failing the request."""
    import psycopg
    last = None
    for i in range(attempts):
        try:
            return fn()
        except psycopg.OperationalError as exc:
            last = exc
            time.sleep(0.7 * (i + 1))
    raise last


def enabled():
    return os.environ.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://"))


def init():
    global _ready
    if _ready:
        return

    def run():
        con = _connect()
        try:
            con.execute("CREATE TABLE IF NOT EXISTS " + TABLE + """ (
                store_id INTEGER NOT NULL,
                month TEXT NOT NULL,
                target NUMERIC(14,2) NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                PRIMARY KEY (store_id, month))""")
            con.commit()
        finally:
            con.close()

    _retry(run)
    _ready = True


def _rows(sql, params=()):
    def run():
        con = _connect()
        try:
            cur = con.execute(sql, params)
            rows = cur.fetchall()
            for r in rows:
                if r.get("updated_at") is not None:
                    r["updated_at"] = r["updated_at"].isoformat()
                if r.get("target") is not None:
                    r["target"] = float(r["target"])
            return rows
        finally:
            con.close()

    return _retry(run)


def for_month(month):
    init()
    rows = _rows("SELECT store_id, month, target, updated_at FROM " + TABLE + " WHERE month = %s", (month,))
    return {r["store_id"]: r["target"] for r in rows}


def list_targets(limit=200):
    init()
    return _rows("SELECT store_id, month, target, updated_at FROM " + TABLE +
                 " ORDER BY updated_at DESC LIMIT " + str(int(limit)))


def set_target(store_id, month, target):
    init()

    def run():
        con = _connect()
        try:
            n = con.execute("SELECT count(*) AS n FROM " + TABLE).fetchone()["n"]
            exists = con.execute("SELECT 1 FROM " + TABLE + " WHERE store_id = %s AND month = %s",
                                 (store_id, month)).fetchone()
            if n >= ROW_CAP and not exists:
                return None
            row = con.execute("INSERT INTO " + TABLE + " (store_id, month, target) VALUES (%s, %s, %s) "
                              "ON CONFLICT (store_id, month) DO UPDATE SET target = EXCLUDED.target, updated_at = now() "
                              "RETURNING store_id, month, target, updated_at",
                              (store_id, month, target)).fetchone()
            con.commit()
            row["target"] = float(row["target"])
            row["updated_at"] = row["updated_at"].isoformat()
            return row
        finally:
            con.close()

    return _retry(run)
