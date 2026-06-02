"""Generate realistic sample data for local development without JIRA/Confluence."""

import random
from datetime import datetime, timedelta

TEAMS = ["Platform", "Frontend", "Backend", "Data", "DevOps", "QA"]
SPRINTS = ["Sprint 23", "Sprint 24", "Sprint 25"]
RELEASES = ["v2.1.0", "v2.2.0", "v3.0.0"]
PRIORITIES = ["Critical", "High", "Medium", "Low"]
STATUSES = [
    "Backlog", "To Do", "In Planning", "Ready",
    "In Progress", "In Development", "In Review",
    "In QA", "Testing", "Ready for Deploy", "Done", "Closed",
]
ISSUE_TYPES = ["Epic", "Feature", "Story", "Task", "Bug", "Sub-task"]

EPIC_SUMMARIES = [
    "User Authentication Overhaul",
    "Payment Gateway Integration",
    "Performance Optimization Initiative",
    "Mobile App Redesign",
    "Data Pipeline Migration",
    "API v3 Development",
    "Compliance & Security Hardening",
    "Search Infrastructure Upgrade",
]

STORY_SUMMARIES = [
    "Implement OAuth2 login flow",
    "Add Stripe payment processing",
    "Optimize database query performance",
    "Redesign user profile page",
    "Migrate ETL jobs to Airflow",
    "Create REST API for orders",
    "Add audit logging for admin actions",
    "Implement full-text search",
    "Add rate limiting to API gateway",
    "Build notification service",
    "Create CI/CD pipeline for mobile",
    "Implement feature flags system",
    "Add monitoring dashboards",
    "Migrate from REST to GraphQL",
    "Implement caching layer",
    "Add RBAC permission system",
    "Build data export functionality",
    "Create automated test suite",
    "Implement webhook system",
    "Add multi-tenancy support",
]

BUG_SUMMARIES = [
    "Login fails with SSO on mobile",
    "Payment timeout on large orders",
    "Memory leak in background worker",
    "Search returns stale results",
    "Dashboard charts not loading",
    "Email notifications delayed",
    "File upload fails for >10MB",
    "API rate limiter too aggressive",
]

TASK_SUMMARIES = [
    "Set up staging environment",
    "Update API documentation",
    "Configure monitoring alerts",
    "Database schema migration",
    "Security vulnerability scan",
    "Update dependencies",
    "Code review automation setup",
    "Load testing configuration",
]


def generate_sample_data() -> dict:
    """Return dict with 'work_items', 'links', and 'confluence_pages'."""
    items = []
    links = []
    now = datetime.utcnow()
    item_counter = 1

    # Generate epics
    epic_keys = []
    for i, summary in enumerate(EPIC_SUMMARIES):
        key = f"PROJ-{item_counter}"
        item_counter += 1
        epic_keys.append(key)
        created = now - timedelta(days=random.randint(30, 120))
        status = random.choice(["In Progress", "In Planning", "Done", "To Do"])
        items.append({
            "jira_key": key,
            "project_key": "PROJ",
            "summary": summary,
            "description": f"Epic for {summary.lower()}",
            "issue_type": "Epic",
            "status": status,
            "priority": random.choice(["High", "Critical"]),
            "assignee": f"lead_{TEAMS[i % len(TEAMS)].lower()}@company.com",
            "reporter": "pm@company.com",
            "team": TEAMS[i % len(TEAMS)],
            "sprint": None,
            "release": random.choice(RELEASES),
            "parent_key": None,
            "story_points": None,
            "labels": f"team-{TEAMS[i % len(TEAMS)].lower()},epic",
            "due_date": (now + timedelta(days=random.randint(14, 90))).isoformat(),
            "created_at": created.isoformat(),
            "updated_at": (created + timedelta(days=random.randint(1, 30))).isoformat(),
            "resolution_date": (now - timedelta(days=random.randint(1, 10))).isoformat() if status == "Done" else None,
        })

    # Generate stories under epics
    story_keys = []
    for summary in STORY_SUMMARIES:
        key = f"PROJ-{item_counter}"
        item_counter += 1
        story_keys.append(key)
        parent = random.choice(epic_keys)
        team = random.choice(TEAMS)
        created = now - timedelta(days=random.randint(7, 60))
        status = random.choice(STATUSES)
        due = now + timedelta(days=random.randint(-10, 30))
        items.append({
            "jira_key": key,
            "project_key": "PROJ",
            "summary": summary,
            "description": f"Story: {summary}",
            "issue_type": "Story",
            "status": status,
            "priority": random.choice(PRIORITIES),
            "assignee": f"dev_{team.lower()}_{random.randint(1,5)}@company.com" if random.random() > 0.15 else None,
            "reporter": f"pm_{random.randint(1,3)}@company.com",
            "team": team,
            "sprint": random.choice(SPRINTS),
            "release": random.choice(RELEASES),
            "parent_key": parent,
            "story_points": random.choice([1, 2, 3, 5, 8, 13]),
            "labels": f"team-{team.lower()},story",
            "due_date": due.isoformat() if random.random() > 0.3 else None,
            "created_at": created.isoformat(),
            "updated_at": (created + timedelta(days=random.randint(1, 14))).isoformat(),
            "resolution_date": (now - timedelta(days=random.randint(1, 5))).isoformat() if status in ("Done", "Closed") else None,
        })

    # Generate bugs
    bug_keys = []
    for summary in BUG_SUMMARIES:
        key = f"PROJ-{item_counter}"
        item_counter += 1
        bug_keys.append(key)
        team = random.choice(TEAMS)
        created = now - timedelta(days=random.randint(3, 40))
        status = random.choice(["Open", "In Progress", "In QA", "Done", "Backlog"])
        items.append({
            "jira_key": key,
            "project_key": "PROJ",
            "summary": summary,
            "description": f"Bug: {summary}",
            "issue_type": "Bug",
            "status": status,
            "priority": random.choice(["Critical", "High", "Medium"]),
            "assignee": f"dev_{team.lower()}_{random.randint(1,5)}@company.com" if random.random() > 0.2 else None,
            "reporter": f"qa_{random.randint(1,3)}@company.com",
            "team": team,
            "sprint": random.choice(SPRINTS),
            "release": None,
            "parent_key": random.choice(epic_keys) if random.random() > 0.5 else None,
            "story_points": random.choice([1, 2, 3, 5]),
            "labels": f"team-{team.lower()},bug",
            "due_date": (now + timedelta(days=random.randint(-5, 14))).isoformat(),
            "created_at": created.isoformat(),
            "updated_at": (created + timedelta(days=random.randint(1, 7))).isoformat(),
            "resolution_date": (now - timedelta(days=random.randint(1, 3))).isoformat() if status == "Done" else None,
        })

    # Generate tasks
    task_keys = []
    for summary in TASK_SUMMARIES:
        key = f"PROJ-{item_counter}"
        item_counter += 1
        task_keys.append(key)
        team = random.choice(TEAMS)
        created = now - timedelta(days=random.randint(5, 30))
        status = random.choice(STATUSES)
        items.append({
            "jira_key": key,
            "project_key": "PROJ",
            "summary": summary,
            "description": f"Task: {summary}",
            "issue_type": "Task",
            "status": status,
            "priority": random.choice(PRIORITIES),
            "assignee": f"dev_{team.lower()}_{random.randint(1,5)}@company.com" if random.random() > 0.1 else None,
            "reporter": f"lead_{team.lower()}@company.com",
            "team": team,
            "sprint": random.choice(SPRINTS),
            "release": random.choice(RELEASES) if random.random() > 0.5 else None,
            "parent_key": random.choice(story_keys) if random.random() > 0.5 else None,
            "story_points": random.choice([1, 2, 3]),
            "labels": f"team-{team.lower()},task",
            "due_date": (now + timedelta(days=random.randint(0, 21))).isoformat() if random.random() > 0.3 else None,
            "created_at": created.isoformat(),
            "updated_at": (created + timedelta(days=random.randint(1, 10))).isoformat(),
            "resolution_date": (now - timedelta(days=random.randint(1, 5))).isoformat() if status in ("Done", "Closed") else None,
        })

    # Generate links between items
    all_work_keys = story_keys + bug_keys + task_keys
    # Blocking relationships
    for _ in range(8):
        src, tgt = random.sample(all_work_keys, 2)
        links.append({"source_key": src, "target_key": tgt, "link_type": "blocks"})
        links.append({"source_key": tgt, "target_key": src, "link_type": "is blocked by"})
    # Dependency relationships
    for _ in range(6):
        src, tgt = random.sample(all_work_keys, 2)
        links.append({"source_key": src, "target_key": tgt, "link_type": "depends on"})
    # Relates-to
    for _ in range(5):
        src, tgt = random.sample(all_work_keys, 2)
        links.append({"source_key": src, "target_key": tgt, "link_type": "relates to"})

    # Confluence pages
    confluence_pages = [
        {
            "page_id": "100001",
            "title": "Release v2.2.0 Plan",
            "space_key": "ENG",
            "content_excerpt": "This page outlines the release plan for v2.2.0 including features, timelines, and dependencies.",
            "url": "https://confluence.example.com/wiki/spaces/ENG/pages/100001",
            "linked_work_items": ",".join(random.sample(epic_keys, min(3, len(epic_keys)))),
            "last_updated": (now - timedelta(days=3)).isoformat(),
        },
        {
            "page_id": "100002",
            "title": "Architecture Decision Record: API v3",
            "space_key": "ENG",
            "content_excerpt": "ADR for the new API v3 design covering authentication, rate limiting, and versioning strategy.",
            "url": "https://confluence.example.com/wiki/spaces/ENG/pages/100002",
            "linked_work_items": ",".join(random.sample(story_keys, min(4, len(story_keys)))),
            "last_updated": (now - timedelta(days=7)).isoformat(),
        },
        {
            "page_id": "100003",
            "title": "Deployment Runbook",
            "space_key": "OPS",
            "content_excerpt": "Step-by-step deployment runbook for production releases including rollback procedures.",
            "url": "https://confluence.example.com/wiki/spaces/OPS/pages/100003",
            "linked_work_items": None,
            "last_updated": (now - timedelta(days=14)).isoformat(),
        },
        {
            "page_id": "100004",
            "title": "Sprint 24 Retrospective",
            "space_key": "ENG",
            "content_excerpt": "Key takeaways from Sprint 24: improved velocity, reduced bug escape rate, need better dependency tracking.",
            "url": "https://confluence.example.com/wiki/spaces/ENG/pages/100004",
            "linked_work_items": ",".join(random.sample(all_work_keys, min(5, len(all_work_keys)))),
            "last_updated": (now - timedelta(days=2)).isoformat(),
        },
        {
            "page_id": "100005",
            "title": "Data Pipeline Migration Plan",
            "space_key": "DATA",
            "content_excerpt": "Migration plan from legacy batch processing to Airflow-based ETL pipelines with detailed milestones.",
            "url": "https://confluence.example.com/wiki/spaces/DATA/pages/100005",
            "linked_work_items": ",".join(random.sample(story_keys, min(3, len(story_keys)))),
            "last_updated": (now - timedelta(days=5)).isoformat(),
        },
    ]

    return {
        "work_items": items,
        "links": links,
        "confluence_pages": confluence_pages,
    }
