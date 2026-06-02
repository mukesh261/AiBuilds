"""Confluence REST API connector for pulling pages and documentation."""

import logging
from datetime import datetime

import httpx

from app.config import ConfluenceConfig

logger = logging.getLogger(__name__)


class ConfluenceConnector:
    def __init__(self, cfg: ConfluenceConfig):
        self._base = cfg.base_url.rstrip("/")
        self._auth = (cfg.email, cfg.api_token)
        self._spaces = cfg.spaces
        self._client = httpx.Client(
            base_url=f"{self._base}/wiki/rest/api",
            auth=self._auth,
            timeout=30.0,
            headers={"Accept": "application/json"},
        )

    def close(self):
        self._client.close()

    def _get(self, path: str, params: dict | None = None) -> dict:
        resp = self._client.get(path, params=params or {})
        resp.raise_for_status()
        return resp.json()

    def fetch_pages(self, space_key: str, start: int = 0, limit: int = 50) -> dict:
        return self._get("/content", {
            "spaceKey": space_key,
            "type": "page",
            "start": start,
            "limit": limit,
            "expand": "body.storage,version,ancestors",
        })

    def fetch_all_pages(self, space_key: str) -> list[dict]:
        all_pages: list[dict] = []
        start = 0
        while True:
            data = self.fetch_pages(space_key, start=start)
            results = data.get("results", [])
            all_pages.extend(results)
            links = data.get("_links", {})
            if "next" not in links or not results:
                break
            start += len(results)
        logger.info("Fetched %d pages from Confluence space %s", len(all_pages), space_key)
        return all_pages

    def normalize_page(self, raw: dict) -> dict:
        body_html = raw.get("body", {}).get("storage", {}).get("value", "")
        excerpt = _strip_html(body_html)[:1000] if body_html else None

        version = raw.get("version", {})
        updated_str = version.get("when")
        updated = None
        if updated_str:
            try:
                updated = datetime.fromisoformat(updated_str.replace("Z", "+00:00"))
            except ValueError:
                pass

        base_url = self._base
        page_link = raw.get("_links", {}).get("webui", "")
        url = f"{base_url}/wiki{page_link}" if page_link else None

        # Extract JIRA keys mentioned in the body (pattern: PROJ-123)
        import re
        jira_keys = re.findall(r"[A-Z][A-Z0-9]+-\d+", body_html)
        unique_keys = list(dict.fromkeys(jira_keys))  # dedupe preserving order

        return {
            "page_id": raw["id"],
            "title": raw.get("title", ""),
            "space_key": raw.get("space", {}).get("key", "") if "space" in raw else "",
            "content_excerpt": excerpt,
            "url": url,
            "linked_work_items": ",".join(unique_keys[:50]) if unique_keys else None,
            "last_updated": updated,
        }


def _strip_html(html: str) -> str:
    import re
    clean = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", clean).strip()
