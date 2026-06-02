"""Tests for JIRA and Confluence connector normalization logic."""

from app.connectors.jira_connector import JiraConnector, _extract_text, _parse_dt
from app.connectors.confluence_connector import _strip_html


class TestJiraTextExtraction:
    def test_extract_none(self):
        assert _extract_text(None) is None

    def test_extract_string(self):
        assert _extract_text("hello world") == "hello world"

    def test_extract_string_truncation(self):
        long_str = "x" * 3000
        result = _extract_text(long_str)
        assert len(result) == 2000

    def test_extract_adf(self):
        adf = {
            "type": "doc",
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": "Hello"},
                        {"type": "text", "text": "World"},
                    ],
                }
            ],
        }
        result = _extract_text(adf)
        assert result == "Hello World"

    def test_extract_empty_adf(self):
        adf = {"type": "doc", "content": []}
        assert _extract_text(adf) is None


class TestParseDatetime:
    def test_parse_none(self):
        assert _parse_dt(None) is None

    def test_parse_iso(self):
        dt = _parse_dt("2024-01-15T10:30:00.000+0000")
        assert dt is not None
        assert dt.year == 2024
        assert dt.month == 1
        assert dt.day == 15

    def test_parse_z_suffix(self):
        dt = _parse_dt("2024-06-01T08:00:00Z")
        assert dt is not None

    def test_parse_invalid(self):
        assert _parse_dt("not-a-date") is None


class TestJiraNormalize:
    def test_normalize_minimal_issue(self):
        from app.config import JiraConfig
        cfg = JiraConfig(base_url="https://x.net", email="a@b.com", api_token="t")
        conn = JiraConnector(cfg)
        raw = {
            "key": "PROJ-1",
            "fields": {
                "summary": "Test issue",
                "description": None,
                "issuetype": {"name": "Story"},
                "status": {"name": "Open"},
                "priority": {"name": "High"},
                "assignee": None,
                "reporter": None,
                "sprint": None,
                "fixVersions": [],
                "parent": None,
                "labels": [],
                "duedate": None,
                "created": "2024-01-01T00:00:00Z",
                "updated": "2024-01-02T00:00:00Z",
                "resolutiondate": None,
                "customfield_10016": None,
                "customfield_10001": None,
                "issuelinks": [],
            },
        }
        result = conn.normalize_issue(raw)
        assert result["jira_key"] == "PROJ-1"
        assert result["issue_type"] == "Story"
        assert result["status"] == "Open"
        assert result["links"] == []
        conn.close()

    def test_normalize_with_links(self):
        from app.config import JiraConfig
        cfg = JiraConfig(base_url="https://x.net", email="a@b.com", api_token="t")
        conn = JiraConnector(cfg)
        raw = {
            "key": "PROJ-2",
            "fields": {
                "summary": "With links",
                "description": None,
                "issuetype": {"name": "Task"},
                "status": {"name": "In Progress"},
                "priority": None,
                "assignee": {"displayName": "Dev User"},
                "reporter": {"displayName": "PM User"},
                "sprint": None,
                "fixVersions": [{"name": "v1.0"}],
                "parent": {"key": "PROJ-1"},
                "labels": ["team-backend"],
                "duedate": "2024-06-01",
                "created": "2024-01-01T00:00:00Z",
                "updated": "2024-01-02T00:00:00Z",
                "resolutiondate": None,
                "customfield_10016": 5,
                "customfield_10001": None,
                "issuelinks": [
                    {
                        "type": {"outward": "blocks"},
                        "outwardIssue": {"key": "PROJ-3"},
                    }
                ],
            },
        }
        result = conn.normalize_issue(raw)
        assert result["assignee"] == "Dev User"
        assert result["release"] == "v1.0"
        assert result["parent_key"] == "PROJ-1"
        assert result["team"] == "backend"
        assert result["story_points"] == 5.0
        assert len(result["links"]) == 1
        assert result["links"][0]["target_key"] == "PROJ-3"
        conn.close()


class TestStripHtml:
    def test_strip_tags(self):
        assert _strip_html("<p>Hello <b>World</b></p>") == "Hello World"

    def test_strip_empty(self):
        assert _strip_html("") == ""

    def test_strip_complex(self):
        html = '<div class="x"><p>Line 1</p><p>Line 2</p></div>'
        result = _strip_html(html)
        assert "Line 1" in result
        assert "Line 2" in result
