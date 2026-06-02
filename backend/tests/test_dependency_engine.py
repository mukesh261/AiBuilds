"""Tests for the dependency analysis engine."""

from app.services.dependency_engine import DependencyEngine
from app.services.ingestion import IngestionService


class TestDependencyEngine:
    def test_build_graph_returns_structure(self, db_session):
        # Ensure data is loaded
        svc = IngestionService(db_session)
        svc.sync_all()

        engine = DependencyEngine(db_session)
        graph = engine.build_graph()

        assert "nodes" in graph
        assert "edges" in graph
        assert "blocked_chains" in graph
        assert "cross_team_deps" in graph
        assert "orphaned_deps" in graph
        assert len(graph["nodes"]) > 0

    def test_build_graph_with_project_filter(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()

        engine = DependencyEngine(db_session)
        graph = engine.build_graph(project="PROJ")
        assert len(graph["nodes"]) > 0

    def test_build_graph_with_team_filter(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()

        engine = DependencyEngine(db_session)
        graph = engine.build_graph(team="Platform")
        # May or may not have items for Platform, but should not error
        assert isinstance(graph["nodes"], list)

    def test_node_structure(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()

        engine = DependencyEngine(db_session)
        graph = engine.build_graph()

        if graph["nodes"]:
            node = graph["nodes"][0]
            assert "key" in node
            assert "summary" in node
            assert "status" in node
            assert "issue_type" in node

    def test_edge_structure(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()

        engine = DependencyEngine(db_session)
        graph = engine.build_graph()

        if graph["edges"]:
            edge = graph["edges"][0]
            assert "source" in edge
            assert "target" in edge
            assert "link_type" in edge
