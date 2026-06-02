"""Tests for the flow identification engine."""

from app.services.flow_engine import FlowEngine
from app.config import AppConfig


def make_engine():
    cfg = AppConfig()
    return FlowEngine(cfg.workflow_stages)


class TestFlowEngine:
    def test_map_known_status(self):
        engine = make_engine()
        assert engine.map_status_to_stage("In Progress") == "Build"
        assert engine.map_status_to_stage("Done") == "Done"
        assert engine.map_status_to_stage("Backlog") == "Intake"
        assert engine.map_status_to_stage("In QA") == "Test"

    def test_map_case_insensitive(self):
        engine = make_engine()
        assert engine.map_status_to_stage("in progress") == "Build"
        assert engine.map_status_to_stage("DONE") == "Done"

    def test_map_unknown_status_defaults_to_intake(self):
        engine = make_engine()
        assert engine.map_status_to_stage("Nonexistent Status") == "Intake"

    def test_stage_order(self):
        engine = make_engine()
        order = engine.get_stage_order()
        assert order[0] == "Intake"
        assert order[-1] == "Done"
        assert len(order) == 7

    def test_get_stage_index(self):
        engine = make_engine()
        assert engine.get_stage_index("Intake") == 0
        assert engine.get_stage_index("Done") == 6
        assert engine.get_stage_index("Unknown") == 0

    def test_is_completed(self):
        engine = make_engine()
        assert engine.is_completed("Done") is True
        assert engine.is_completed("Build") is False

    def test_get_bottleneck(self):
        engine = make_engine()
        counts = {"Intake": 5, "Build": 20, "Test": 10, "Done": 50}
        assert engine.get_bottleneck(counts) == "Build"

    def test_get_bottleneck_empty(self):
        engine = make_engine()
        assert engine.get_bottleneck({"Done": 50, "Intake": 3}) is None

    def test_get_bottleneck_no_active(self):
        engine = make_engine()
        assert engine.get_bottleneck({}) is None
