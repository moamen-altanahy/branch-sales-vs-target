"""The branch figures come from Postgres, and they match the published cube.

 1. parity - the months, the 1,115 store series, the promo effect and the raw
    counts, rebuilt by SQL from the seeded rows, equal data/cube.json;
 2. no file fallback - with no database configured the API refuses with 503.
"""
import json
import os

import pytest
from fastapi.testclient import TestClient

from app import aggregates, main as main_mod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLISHED = json.load(open(os.path.join(ROOT, "data", "cube.json"), encoding="utf-8"))

needs_db = pytest.mark.skipif(not aggregates.enabled(), reason="DATABASE_URL is not set")


@pytest.fixture(scope="module")
def served():
    aggregates.seed()
    return aggregates.load()


def _close(a, b, path="$"):
    if isinstance(a, dict) and isinstance(b, dict):
        assert set(a) == set(b), "%s: keys differ: %s" % (path, set(a) ^ set(b))
        for k in a:
            _close(a[k], b[k], path + "." + str(k))
    elif isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b), "%s: length %d != %d" % (path, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            _close(x, y, path + "[%d]" % i)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        assert abs(float(a) - float(b)) <= 0.011, "%s: %r != %r" % (path, a, b)
    else:
        assert a == b, "%s: %r != %r" % (path, a, b)


@needs_db
@pytest.mark.parametrize("section", ["months", "stores", "promo_effect", "raw"])
def test_section_from_sql_matches_the_published_cube(served, section):
    _close(served[section], PUBLISHED[section], "$." + section)


@needs_db
def test_the_cube_is_rows_in_the_database(served):
    """1,115 stores over 31 months: the sales series is a table, not an array in a file."""
    assert len(served["stores"]) == 1115
    assert len(served["months"]) == 31
    assert sum(len(s["s"]) for s in served["stores"]) == 1115 * 31


@needs_db
def test_the_review_is_computed_from_the_sql_rows(served):
    client = TestClient(main_mod.app)
    body = client.get("/api/review", params={"month": "2015-06", "growth": 5}).json()
    assert body["kpi"]["n"] == 1115
    assert body["kpi"]["month"] == "2015-06"
    trend = client.get("/api/trend").json()["trend"]
    assert len(trend) == len(served["months"]) - 12


def test_without_a_database_the_api_refuses_instead_of_reading_the_file(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(main_mod, "_PAYLOAD", {"data": None})
    client = TestClient(main_mod.app, raise_server_exceptions=False)
    r = client.get("/api/review")
    assert r.status_code == 503
    assert "database" in r.text.lower()
