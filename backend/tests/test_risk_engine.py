"""Tests for the risk scoring engine."""

from datetime import datetime, timedelta

from app.services.risk_engine import RiskEngine


def make_engine():
    return RiskEngine()


class TestRiskEngine:
    def test_done_item_has_zero_risk(self):
        engine = make_engine()
        item = {"status": "Done", "assignee": None, "due_date": None, "updated_at": None, "priority": None}
        score, factors = engine.score(item)
        assert score == 0.0
        assert factors == []

    def test_closed_item_has_zero_risk(self):
        engine = make_engine()
        item = {"status": "Closed", "assignee": "dev@co.com", "due_date": None, "updated_at": None, "priority": None}
        score, factors = engine.score(item)
        assert score == 0.0

    def test_overdue_item(self):
        engine = make_engine()
        past = (datetime.utcnow() - timedelta(days=5)).isoformat()
        item = {
            "status": "In Progress",
            "assignee": "dev@co.com",
            "due_date": past,
            "updated_at": datetime.utcnow().isoformat(),
            "priority": "Medium",
        }
        score, factors = engine.score(item)
        assert score >= 30
        assert any("overdue" in f for f in factors)

    def test_unassigned_item(self):
        engine = make_engine()
        item = {
            "status": "In Progress",
            "assignee": None,
            "due_date": (datetime.utcnow() + timedelta(days=10)).isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "priority": "Medium",
        }
        score, factors = engine.score(item)
        assert "unassigned" in factors

    def test_stagnant_item(self):
        engine = make_engine()
        old_update = (datetime.utcnow() - timedelta(days=20)).isoformat()
        item = {
            "status": "In Progress",
            "assignee": "dev@co.com",
            "due_date": (datetime.utcnow() + timedelta(days=10)).isoformat(),
            "updated_at": old_update,
            "priority": "Medium",
        }
        score, factors = engine.score(item)
        assert any("stagnant" in f for f in factors)
        assert score >= 20

    def test_no_due_date(self):
        engine = make_engine()
        item = {
            "status": "To Do",
            "assignee": "dev@co.com",
            "due_date": None,
            "updated_at": datetime.utcnow().isoformat(),
            "priority": "Low",
        }
        score, factors = engine.score(item)
        assert "no_due_date" in factors

    def test_high_priority_not_started(self):
        engine = make_engine()
        item = {
            "status": "Backlog",
            "assignee": "dev@co.com",
            "due_date": (datetime.utcnow() + timedelta(days=10)).isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "priority": "Critical",
        }
        score, factors = engine.score(item)
        assert "high_priority_not_started" in factors

    def test_multiple_risk_factors(self):
        engine = make_engine()
        past = (datetime.utcnow() - timedelta(days=5)).isoformat()
        old_update = (datetime.utcnow() - timedelta(days=30)).isoformat()
        item = {
            "status": "Backlog",
            "assignee": None,
            "due_date": past,
            "updated_at": old_update,
            "priority": "Critical",
        }
        score, factors = engine.score(item)
        assert len(factors) >= 3
        assert score <= 100

    def test_score_capped_at_100(self):
        engine = make_engine()
        past = (datetime.utcnow() - timedelta(days=100)).isoformat()
        item = {
            "status": "Blocked",
            "assignee": None,
            "due_date": past,
            "updated_at": past,
            "priority": "Critical",
        }
        score, _ = engine.score(item)
        assert score <= 100


class TestSeverityLabel:
    def test_critical(self):
        assert RiskEngine.severity_label(70) == "critical"

    def test_high(self):
        assert RiskEngine.severity_label(45) == "high"

    def test_medium(self):
        assert RiskEngine.severity_label(25) == "medium"

    def test_low(self):
        assert RiskEngine.severity_label(10) == "low"

    def test_boundary_60(self):
        assert RiskEngine.severity_label(60) == "critical"

    def test_boundary_40(self):
        assert RiskEngine.severity_label(40) == "high"

    def test_boundary_20(self):
        assert RiskEngine.severity_label(20) == "medium"
