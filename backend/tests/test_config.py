"""Tests for app.config module."""

import os
from unittest.mock import patch

from app.config import AppConfig, JiraConfig, ConfluenceConfig


class TestJiraConfig:
    def test_from_env_empty(self):
        with patch.dict(os.environ, {}, clear=True):
            cfg = JiraConfig.from_env()
            assert cfg.base_url == ""
            assert cfg.is_configured is False

    def test_from_env_configured(self):
        env = {
            "JIRA_BASE_URL": "https://test.atlassian.net",
            "JIRA_EMAIL": "user@test.com",
            "JIRA_API_TOKEN": "tok123",
            "JIRA_PROJECTS": "PROJ, TEAM",
        }
        with patch.dict(os.environ, env, clear=True):
            cfg = JiraConfig.from_env()
            assert cfg.base_url == "https://test.atlassian.net"
            assert cfg.is_configured is True
            assert cfg.projects == ["PROJ", "TEAM"]

    def test_is_configured_partial(self):
        cfg = JiraConfig(base_url="https://x.net", email="", api_token="t")
        assert cfg.is_configured is False


class TestConfluenceConfig:
    def test_from_env_empty(self):
        with patch.dict(os.environ, {}, clear=True):
            cfg = ConfluenceConfig.from_env()
            assert cfg.is_configured is False

    def test_from_env_configured(self):
        env = {
            "CONFLUENCE_BASE_URL": "https://test.atlassian.net",
            "CONFLUENCE_EMAIL": "user@test.com",
            "CONFLUENCE_API_TOKEN": "tok",
            "CONFLUENCE_SPACES": "ENG,OPS",
        }
        with patch.dict(os.environ, env, clear=True):
            cfg = ConfluenceConfig.from_env()
            assert cfg.is_configured is True
            assert cfg.spaces == ["ENG", "OPS"]


class TestAppConfig:
    def test_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            cfg = AppConfig.from_env()
            assert cfg.use_mock_data is True
            assert "http://localhost:5173" in cfg.cors_origins
            assert cfg.sync_interval_minutes == 30

    def test_mock_disabled(self):
        with patch.dict(os.environ, {"USE_MOCK_DATA": "false"}, clear=True):
            cfg = AppConfig.from_env()
            assert cfg.use_mock_data is False

    def test_workflow_stages_present(self):
        cfg = AppConfig()
        assert "Intake" in cfg.workflow_stages
        assert "Done" in cfg.workflow_stages
        assert "Build" in cfg.workflow_stages
