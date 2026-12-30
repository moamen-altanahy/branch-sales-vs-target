"""The dashboard is its own page over the same rows: its maths, its English default, its route."""

from fastapi.testclient import TestClient

from app import dashboard


def test_a_parent_node_adds_its_children_up():
    kids = [
        {"actual": 120.0, "target": 100.0, "attainment": 1.2, "branches": 1, "hit": 1},
        {"actual": 80.0, "target": 100.0, "attainment": 0.8, "branches": 1, "hit": 0},
    ]
    node = dashboard._node("All branches", "all", kids, 5.0)
    assert node["actual"] == 200.0
    assert node["target"] == 200.0
    assert node["attainment"] == 1.0
    assert node["branches"] == 2
    assert node["hit"] == 1


def test_a_node_without_a_target_says_nothing_rather_than_zero():
    kids = [{"actual": 50.0, "target": None, "attainment": None, "branches": 1, "hit": 0}]
    node = dashboard._node("All branches", "all", kids, 5.0)
    assert node["target"] == 0
    assert node["attainment"] is None


def test_the_page_is_english_by_default_with_the_arabic_switch_behind_it():
    assert 'lang="en"' in dashboard.PAGE
    assert 'dir="ltr"' in dashboard.PAGE
    assert "العربية" in dashboard.PAGE
    for part in ("api/dash/data", "api/dash/branch", "Replay"):
        assert part in dashboard.PAGE


def test_the_dashboard_route_answers_and_keeps_the_review_page():
    from api.index import app

    client = TestClient(app)
    page = client.get("/dashboard")
    assert page.status_code == 200
    assert "Branch sales vs target" in page.text
    assert "Rossmann" in page.text
