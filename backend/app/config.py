"""Application configuration loaded from environment variables."""

import os
from dataclasses import dataclass, field


@dataclass
class JiraConfig:
    base_url: str = ""
    email: str = ""
    api_token: str = ""
    projects: list[str] = field(default_factory=list)

    @classmethod
    def from_env(cls) -> "JiraConfig":
        projects_raw = os.getenv("JIRA_PROJECTS", "")
        return cls(
            base_url=os.getenv("JIRA_BASE_URL", ""),
            email=os.getenv("JIRA_EMAIL", ""),
            api_token=os.getenv("JIRA_API_TOKEN", ""),
            projects=[p.strip() for p in projects_raw.split(",") if p.strip()],
        )

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and self.email and self.api_token)


@dataclass
class ConfluenceConfig:
    base_url: str = ""
    email: str = ""
    api_token: str = ""
    spaces: list[str] = field(default_factory=list)

    @classmethod
    def from_env(cls) -> "ConfluenceConfig":
        spaces_raw = os.getenv("CONFLUENCE_SPACES", "")
        return cls(
            base_url=os.getenv("CONFLUENCE_BASE_URL", ""),
            email=os.getenv("CONFLUENCE_EMAIL", ""),
            api_token=os.getenv("CONFLUENCE_API_TOKEN", ""),
            spaces=[s.strip() for s in spaces_raw.split(",") if s.strip()],
        )

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and self.email and self.api_token)


@dataclass
class AppConfig:
    database_url: str = ""
    use_mock_data: bool = True
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:5173"])
    sync_interval_minutes: int = 30
    jira: JiraConfig = field(default_factory=JiraConfig)
    confluence: ConfluenceConfig = field(default_factory=ConfluenceConfig)

    # Configurable workflow stage mapping
    workflow_stages: dict[str, list[str]] = field(default_factory=lambda: {
        "Intake": ["Open", "New", "To Do", "Backlog"],
        "Planning": ["In Planning", "Refinement", "Ready"],
        "Build": ["In Progress", "In Development", "Coding"],
        "Review": ["In Review", "Code Review", "Peer Review"],
        "Test": ["In QA", "Testing", "In Test", "QA"],
        "Deploy": ["Ready for Deploy", "Deploying", "In Staging"],
        "Done": ["Done", "Closed", "Resolved", "Released"],
    })

    @classmethod
    def from_env(cls) -> "AppConfig":
        use_mock = os.getenv("USE_MOCK_DATA", "true").lower() in ("true", "1", "yes")
        cors_raw = os.getenv("CORS_ORIGINS", "http://localhost:5173")
        return cls(
            database_url=os.getenv("DATABASE_URL", "sqlite:///./delivery_monitor.db"),
            use_mock_data=use_mock,
            cors_origins=[o.strip() for o in cors_raw.split(",")],
            sync_interval_minutes=int(os.getenv("SYNC_INTERVAL_MINUTES", "30")),
            jira=JiraConfig.from_env(),
            confluence=ConfluenceConfig.from_env(),
        )


config = AppConfig.from_env()
