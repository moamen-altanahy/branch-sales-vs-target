"""The star schema is exported from the database, and its keys hold."""
import csv
import pytest

from app import aggregates
from scripts.export_star import export

needs_db = pytest.mark.skipif(not aggregates.enabled(), reason="DATABASE_URL is not set")


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@pytest.fixture()
def exported(tmp_path):
    return export(tmp_path), tmp_path


@needs_db
def test_the_export_writes_one_row_per_row_in_the_database(exported):
    counts, _ = exported
    conn = aggregates._connect()
    for table, name in (("branch_month", "fact_store_month"), ("branch_promo_effect", "fact_promo_effect")):
        n = conn.execute("SELECT COUNT(*) AS n FROM " + table).fetchone()["n"]
        assert counts[name] == n, f"{name} is {counts[name]} rows, the database has {n}"
    assert counts["dim_store"] == conn.execute(
        "SELECT COUNT(DISTINCT store_id) AS n FROM branch_month").fetchone()["n"]
    assert counts["dim_date"] == conn.execute(
        "SELECT COUNT(DISTINCT month) AS n FROM branch_month").fetchone()["n"]


@needs_db
def test_every_fact_key_has_its_dimension_row(exported):
    _, path = exported
    stores = {r["store_id"] for r in _read(path / "dim_store.csv")}
    dates = {r["date_key"] for r in _read(path / "dim_date.csv")}
    facts = _read(path / "fact_store_month.csv")
    assert facts, "the store-month fact is empty"
    assert {r["store_id"] for r in facts} <= stores
    assert {r["date_key"] for r in facts} <= dates


@needs_db
def test_no_value_came_back_as_a_python_bytes_literal(exported):
    counts, path = exported
    for name in counts:
        for row in _read(path / f"{name}.csv"):
            for value in row.values():
                assert not value.startswith("b'") and not value.startswith('b"'), f"{name}.csv carries {value!r}"


@needs_db
def test_the_committed_files_are_that_export(exported):
    counts, path = exported
    from pathlib import Path

    committed = Path(__file__).resolve().parents[1] / "data" / "star"
    for name, n in counts.items():
        shipped = _read(committed / f"{name}.csv")
        assert list(shipped[0].keys()) == list(_read(path / f"{name}.csv")[0].keys())
        assert len(shipped) == n, f"data/star/{name}.csv is stale: {n} rows in the database"
