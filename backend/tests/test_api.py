"""Integration tests for API endpoints."""

import pytest


class TestHealthEndpoint:
    def test_health(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert "mock_mode" in data


class TestDashboardAPI:
    def test_overview(self, client):
        resp = client.get("/api/dashboard/overview")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_items" in data
        assert data["total_items"] > 0
        assert "by_status" in data
        assert "by_type" in data
        assert "completion_rate" in data
        assert "at_risk_count" in data

    def test_overview_with_filters(self, client):
        resp = client.get("/api/dashboard/overview", params={"project": "PROJ"})
        assert resp.status_code == 200
        assert resp.json()["total_items"] > 0

    def test_progress_by_team(self, client):
        resp = client.get("/api/dashboard/progress", params={"group_by": "team"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["group_by"] == "team"
        assert len(data["groups"]) > 0

    def test_progress_by_sprint(self, client):
        resp = client.get("/api/dashboard/progress", params={"group_by": "sprint"})
        assert resp.status_code == 200
        assert resp.json()["group_by"] == "sprint"

    def test_progress_by_release(self, client):
        resp = client.get("/api/dashboard/progress", params={"group_by": "release"})
        assert resp.status_code == 200

    def test_filter_options(self, client):
        resp = client.get("/api/dashboard/filters")
        assert resp.status_code == 200
        data = resp.json()
        assert "projects" in data
        assert "teams" in data
        assert "sprints" in data
        assert "releases" in data


class TestFlowAPI:
    def test_flow_view(self, client):
        resp = client.get("/api/flow/")
        assert resp.status_code == 200
        data = resp.json()
        assert "stages" in data
        assert "stage_order" in data
        assert len(data["stages"]) == 7
        # Check stage order
        assert data["stage_order"][0] == "Intake"
        assert data["stage_order"][-1] == "Done"

    def test_flow_with_filter(self, client):
        resp = client.get("/api/flow/", params={"team": "Platform"})
        assert resp.status_code == 200


class TestDependenciesAPI:
    def test_dependency_graph(self, client):
        resp = client.get("/api/dependencies/")
        assert resp.status_code == 200
        data = resp.json()
        assert "nodes" in data
        assert "edges" in data
        assert "blocked_chains" in data
        assert "cross_team_deps" in data
        assert "orphaned_deps" in data
        assert len(data["nodes"]) > 0


class TestRisksAPI:
    def test_risk_summary(self, client):
        resp = client.get("/api/risks/")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_at_risk" in data
        assert "critical" in data
        assert "high" in data
        assert "medium" in data
        assert "risk_by_type" in data
        assert "risk_by_team" in data

    def test_risk_with_filter(self, client):
        resp = client.get("/api/risks/", params={"project": "PROJ"})
        assert resp.status_code == 200


class TestWorkItemsAPI:
    def test_list_work_items(self, client):
        resp = client.get("/api/work-items")
        assert resp.status_code == 200
        items = resp.json()
        assert len(items) > 0
        assert "jira_key" in items[0]

    def test_list_with_filter(self, client):
        resp = client.get("/api/work-items", params={"issue_type": "Epic"})
        assert resp.status_code == 200
        items = resp.json()
        for item in items:
            assert item["issue_type"] == "Epic"

    def test_get_work_item(self, client):
        # First get list to find a key
        items = client.get("/api/work-items").json()
        key = items[0]["jira_key"]
        resp = client.get(f"/api/work-items/{key}")
        assert resp.status_code == 200
        assert resp.json()["jira_key"] == key

    def test_get_nonexistent_item(self, client):
        resp = client.get("/api/work-items/NONEXIST-999")
        assert resp.status_code == 404


class TestConfluenceAPI:
    def test_list_pages(self, client):
        resp = client.get("/api/confluence-pages")
        assert resp.status_code == 200
        pages = resp.json()
        assert len(pages) > 0
        assert "page_id" in pages[0]


class TestSyncAPI:
    def test_sync_status(self, client):
        resp = client.get("/api/sync/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "work_items_count" in data
        assert "confluence_pages_count" in data

    def test_sync_all(self, client):
        resp = client.post("/api/sync/all")
        assert resp.status_code == 200
        assert "results" in resp.json()
