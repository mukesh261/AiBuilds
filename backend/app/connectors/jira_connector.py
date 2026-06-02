"""JIRA REST API connector for pulling issues, hierarchy, links, and metadata."""

import logging
from datetime import datetime
from typing import Any

import httpx

from app.config import JiraConfig

logger = logging.getLogger(__name__)


class JiraConnector:
    def __init__(self, cfg: JiraConfig):
        self._base = cfg.base_url.rstrip("/")
        self._auth = (cfg.email, cfg.api_token)
        self._projects = cfg.projects
        self._client = httpx.Client(
            base_url=f"{self._base}/rest/api/3",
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

    def fetch_issues(self, project_key: str, start_at: int = 0, max_results: int = 100) -> dict:
        jql = f"project = {project_key} ORDER BY updated DESC"
        fields = (
            "summary,description,issuetype,status,priority,assignee,reporter,"
            "sprint,fixVersions,parent,labels,duedate,created,updated,"
            "resolutiondate,story_points,customfield_10016,issuelinks,"
            "customfield_10001"
        )
        return self._get("/search", {
            "jql": jql,
            "startAt": start_at,
            "maxResults": max_results,
            "fields": fields,
        })

    def fetch_all_issues(self, project_key: str) -> list[dict]:
        all_issues: list[dict] = []
        start = 0
        while True:
            data = self.fetch_issues(project_key, start_at=start)
            issues = data.get("issues", [])
            all_issues.extend(issues)
            total = data.get("total", 0)
            if start + len(issues) >= total:
                break
            start += len(issues)
        logger.info("Fetched %d issues from JIRA project %s", len(all_issues), project_key)
        return all_issues

    def normalize_issue(self, raw: dict) -> dict[str, Any]:
        fields = raw.get("fields", {})
        assignee = fields.get("assignee")
        reporter = fields.get("reporter")
        parent = fields.get("parent")
        priority = fields.get("priority")
        status = fields.get("status", {})
        issuetype = fields.get("issuetype", {})

        # Sprint: try customfield_10001 (Scrum sprint) or sprint field
        sprint_field = fields.get("sprint") or fields.get("customfield_10001")
        sprint_name = None
        if isinstance(sprint_field, dict):
            sprint_name = sprint_field.get("name")
        elif isinstance(sprint_field, list) and sprint_field:
            active = [s for s in sprint_field if isinstance(s, dict) and s.get("state") == "active"]
            sprint_name = active[0]["name"] if active else sprint_field[-1].get("name") if isinstance(sprint_field[-1], dict) else None

        # Release / fixVersions
        fix_versions = fields.get("fixVersions", [])
        release_name = fix_versions[0].get("name") if fix_versions else None

        # Story points: try customfield_10016 (common) or story_points
        story_points = fields.get("customfield_10016") or fields.get("story_points")

        # Links
        links = []
        for link in fields.get("issuelinks", []):
            if "outwardIssue" in link:
                links.append({
                    "target_key": link["outwardIssue"]["key"],
                    "link_type": link["type"]["outward"],
                })
            if "inwardIssue" in link:
                links.append({
                    "target_key": link["inwardIssue"]["key"],
                    "link_type": link["type"]["inward"],
                })

        labels_list = fields.get("labels", [])
        # Derive team from labels or component (heuristic)
        team = None
        for label in labels_list:
            if label.lower().startswith("team-"):
                team = label.replace("team-", "").replace("Team-", "")
                break

        return {
            "jira_key": raw["key"],
            "project_key": raw["key"].split("-")[0],
            "summary": fields.get("summary", ""),
            "description": _extract_text(fields.get("description")),
            "issue_type": issuetype.get("name", ""),
            "status": status.get("name", ""),
            "priority": priority.get("name") if priority else None,
            "assignee": assignee.get("displayName") if assignee else None,
            "reporter": reporter.get("displayName") if reporter else None,
            "team": team,
            "sprint": sprint_name,
            "release": release_name,
            "parent_key": parent.get("key") if parent else None,
            "story_points": float(story_points) if story_points else None,
            "labels": ",".join(labels_list) if labels_list else None,
            "due_date": _parse_dt(fields.get("duedate")),
            "created_at": _parse_dt(fields.get("created")),
            "updated_at": _parse_dt(fields.get("updated")),
            "resolution_date": _parse_dt(fields.get("resolutiondate")),
            "links": links,
        }


def _extract_text(desc: Any) -> str | None:
    if desc is None:
        return None
    if isinstance(desc, str):
        return desc[:2000]
    # Atlassian Document Format
    if isinstance(desc, dict):
        parts: list[str] = []
        for block in desc.get("content", []):
            for inline in block.get("content", []):
                if inline.get("type") == "text":
                    parts.append(inline.get("text", ""))
        return " ".join(parts)[:2000] if parts else None
    return None


def _parse_dt(val: str | None) -> datetime | None:
    if not val:
        return None
    try:
        return datetime.fromisoformat(val.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
