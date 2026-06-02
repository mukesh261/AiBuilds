"""Data ingestion service: pulls from JIRA/Confluence or loads mock data."""

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.config import config
from app.connectors.confluence_connector import ConfluenceConnector
from app.connectors.jira_connector import JiraConnector
from app.mock.sample_data import generate_sample_data
from app.models.work_item import (
    ConfluencePage,
    SyncLog,
    WorkItem,
    WorkItemLink,
)
from app.services.flow_engine import FlowEngine
from app.services.risk_engine import RiskEngine

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(self, db: Session):
        self.db = db
        self.flow_engine = FlowEngine(config.workflow_stages)
        self.risk_engine = RiskEngine()

    def sync_all(self) -> list[dict]:
        """Run full sync from all sources. Returns list of sync status dicts."""
        results = []
        if config.use_mock_data:
            results.append(self._load_mock_data())
        else:
            if config.jira.is_configured:
                results.append(self._sync_jira())
            if config.confluence.is_configured:
                results.append(self._sync_confluence())
        return results

    def sync_jira(self) -> dict:
        if config.use_mock_data:
            return self._load_mock_data()
        return self._sync_jira()

    def sync_confluence(self) -> dict:
        if config.use_mock_data:
            return self._load_mock_data()
        return self._sync_confluence()

    def _load_mock_data(self) -> dict:
        log = SyncLog(source="mock", status="running")
        self.db.add(log)
        self.db.commit()
        try:
            data = generate_sample_data()
            count = self._upsert_items(data["work_items"], data["links"])
            self._upsert_confluence(data["confluence_pages"])
            log.status = "success"
            log.items_synced = count
            log.completed_at = datetime.utcnow()
            self.db.commit()
            logger.info("Loaded %d mock items", count)
            return {"source": "mock", "status": "success", "items_synced": count}
        except Exception as e:
            log.status = "error"
            log.error_message = str(e)
            log.completed_at = datetime.utcnow()
            self.db.commit()
            logger.exception("Mock data load failed")
            return {"source": "mock", "status": "error", "error": str(e)}

    def _sync_jira(self) -> dict:
        log = SyncLog(source="jira", status="running")
        self.db.add(log)
        self.db.commit()
        try:
            connector = JiraConnector(config.jira)
            all_items: list[dict] = []
            all_links: list[dict] = []
            for project in config.jira.projects:
                raw_issues = connector.fetch_all_issues(project)
                for raw in raw_issues:
                    normalized = connector.normalize_issue(raw)
                    links = normalized.pop("links", [])
                    all_items.append(normalized)
                    all_links.extend(links)
            connector.close()

            count = self._upsert_items(all_items, all_links)
            log.status = "success"
            log.items_synced = count
            log.completed_at = datetime.utcnow()
            self.db.commit()
            logger.info("Synced %d items from JIRA", count)
            return {"source": "jira", "status": "success", "items_synced": count}
        except Exception as e:
            log.status = "error"
            log.error_message = str(e)
            log.completed_at = datetime.utcnow()
            self.db.commit()
            logger.exception("JIRA sync failed")
            return {"source": "jira", "status": "error", "error": str(e)}

    def _sync_confluence(self) -> dict:
        log = SyncLog(source="confluence", status="running")
        self.db.add(log)
        self.db.commit()
        try:
            connector = ConfluenceConnector(config.confluence)
            all_pages: list[dict] = []
            for space in config.confluence.spaces:
                raw_pages = connector.fetch_all_pages(space)
                for raw in raw_pages:
                    all_pages.append(connector.normalize_page(raw))
            connector.close()

            self._upsert_confluence(all_pages)
            log.status = "success"
            log.items_synced = len(all_pages)
            log.completed_at = datetime.utcnow()
            self.db.commit()
            logger.info("Synced %d pages from Confluence", len(all_pages))
            return {"source": "confluence", "status": "success", "items_synced": len(all_pages)}
        except Exception as e:
            log.status = "error"
            log.error_message = str(e)
            log.completed_at = datetime.utcnow()
            self.db.commit()
            logger.exception("Confluence sync failed")
            return {"source": "confluence", "status": "error", "error": str(e)}

    def _upsert_items(self, items: list[dict], links: list[dict]) -> int:
        # Clear and reload for MVP simplicity
        self.db.query(WorkItem).delete()
        self.db.query(WorkItemLink).delete()
        self.db.flush()

        for item_data in items:
            stage = self.flow_engine.map_status_to_stage(item_data.get("status", ""))
            risk_score, risk_factors = self.risk_engine.score(item_data)
            item_data.pop("links", None)  # remove if present

            # Parse date strings
            for date_field in ("due_date", "created_at", "updated_at", "resolution_date"):
                val = item_data.get(date_field)
                if isinstance(val, str):
                    try:
                        item_data[date_field] = datetime.fromisoformat(val.replace("Z", "+00:00"))
                    except (ValueError, AttributeError):
                        item_data[date_field] = None

            item = WorkItem(
                **item_data,
                flow_stage=stage,
                risk_score=risk_score,
                risk_factors=",".join(risk_factors) if risk_factors else None,
            )
            self.db.add(item)

        for link_data in links:
            link = WorkItemLink(**link_data)
            self.db.add(link)

        self.db.commit()
        return len(items)

    def _upsert_confluence(self, pages: list[dict]) -> int:
        self.db.query(ConfluencePage).delete()
        self.db.flush()
        for page_data in pages:
            val = page_data.get("last_updated")
            if isinstance(val, str):
                try:
                    page_data["last_updated"] = datetime.fromisoformat(val.replace("Z", "+00:00"))
                except (ValueError, AttributeError):
                    page_data["last_updated"] = None
            page = ConfluencePage(**page_data)
            self.db.add(page)
        self.db.commit()
        return len(pages)
