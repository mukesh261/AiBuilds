"""Tests for mock data generation."""

from app.mock.sample_data import generate_sample_data


class TestMockDataGeneration:
    def test_generates_work_items(self):
        data = generate_sample_data()
        assert "work_items" in data
        assert len(data["work_items"]) > 0

    def test_generates_links(self):
        data = generate_sample_data()
        assert "links" in data
        assert len(data["links"]) > 0

    def test_generates_confluence_pages(self):
        data = generate_sample_data()
        assert "confluence_pages" in data
        assert len(data["confluence_pages"]) > 0

    def test_work_item_structure(self):
        data = generate_sample_data()
        item = data["work_items"][0]
        required_fields = [
            "jira_key", "project_key", "summary", "issue_type",
            "status", "priority", "created_at",
        ]
        for field in required_fields:
            assert field in item, f"Missing field: {field}"

    def test_includes_all_issue_types(self):
        data = generate_sample_data()
        types = {item["issue_type"] for item in data["work_items"]}
        assert "Epic" in types
        assert "Story" in types
        assert "Bug" in types
        assert "Task" in types

    def test_epics_have_no_parent(self):
        data = generate_sample_data()
        epics = [i for i in data["work_items"] if i["issue_type"] == "Epic"]
        for epic in epics:
            assert epic["parent_key"] is None

    def test_link_structure(self):
        data = generate_sample_data()
        link = data["links"][0]
        assert "source_key" in link
        assert "target_key" in link
        assert "link_type" in link

    def test_confluence_page_structure(self):
        data = generate_sample_data()
        page = data["confluence_pages"][0]
        assert "page_id" in page
        assert "title" in page
        assert "space_key" in page

    def test_deterministic_count_ranges(self):
        data = generate_sample_data()
        # Should have 8 epics + 20 stories + 8 bugs + 8 tasks = 44
        assert len(data["work_items"]) == 44
        assert len(data["confluence_pages"]) == 5
