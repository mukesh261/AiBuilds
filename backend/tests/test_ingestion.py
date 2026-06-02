"""Tests for the ingestion service."""

from app.models.work_item import WorkItem, WorkItemLink, ConfluencePage
from app.services.ingestion import IngestionService


class TestIngestionService:
    def test_sync_all_mock(self, db_session):
        svc = IngestionService(db_session)
        results = svc.sync_all()
        assert len(results) > 0
        assert results[0]["status"] == "success"
        assert results[0]["items_synced"] > 0

    def test_work_items_loaded(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()
        count = db_session.query(WorkItem).count()
        assert count == 44

    def test_links_loaded(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()
        count = db_session.query(WorkItemLink).count()
        assert count > 0

    def test_confluence_pages_loaded(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()
        count = db_session.query(ConfluencePage).count()
        assert count == 5

    def test_flow_stages_assigned(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()
        items = db_session.query(WorkItem).all()
        for item in items:
            assert item.flow_stage is not None

    def test_risk_scores_calculated(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()
        items = db_session.query(WorkItem).all()
        # At least some items should have risk > 0
        risky = [i for i in items if i.risk_score > 0]
        assert len(risky) > 0

    def test_sync_idempotent(self, db_session):
        svc = IngestionService(db_session)
        svc.sync_all()
        count1 = db_session.query(WorkItem).count()
        svc.sync_all()
        count2 = db_session.query(WorkItem).count()
        assert count1 == count2
