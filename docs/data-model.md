# Data Model

## Entity Relationship

```
WorkItem (1) ──── (N) WorkItemLink
    │
    │ parent_key
    │
WorkItem (parent)

ConfluencePage ──── linked_work_items (comma-separated keys)

FlowStageRecord ──── work_item_key → WorkItem.jira_key

SyncLog (tracks sync operations)
```

## Tables

### work_items
| Column          | Type        | Description                                |
|-----------------|-------------|--------------------------------------------|
| id              | Integer PK  | Auto-increment ID                          |
| jira_key        | String(50)  | JIRA issue key (e.g., PROJ-123), unique    |
| project_key     | String(20)  | Project identifier                         |
| summary         | String(500) | Issue title/summary                        |
| description     | Text        | Issue description (truncated)              |
| issue_type      | String(50)  | Epic, Story, Task, Bug, Feature, Sub-task  |
| status          | String(50)  | Current JIRA status                        |
| priority        | String(20)  | Critical, High, Medium, Low                |
| assignee        | String(100) | Display name of assignee                   |
| reporter        | String(100) | Display name of reporter                   |
| team            | String(100) | Team name (derived from labels)            |
| sprint          | String(100) | Active sprint name                         |
| release         | String(100) | Fix version / release name                 |
| parent_key      | String(50)  | Parent issue key (hierarchy)               |
| story_points    | Float       | Estimated story points                     |
| labels          | Text        | Comma-separated labels                     |
| due_date        | DateTime    | Due date                                   |
| created_at      | DateTime    | Issue creation date                        |
| updated_at      | DateTime    | Last update date                           |
| resolution_date | DateTime    | When resolved/closed                       |
| flow_stage      | String(50)  | Mapped workflow stage                      |
| risk_score      | Float       | Calculated risk score (0-100)              |
| risk_factors    | Text        | Comma-separated risk factor identifiers    |
| synced_at       | DateTime    | When this record was last synced           |

### work_item_links
| Column      | Type       | Description                           |
|-------------|------------|---------------------------------------|
| id          | Integer PK | Auto-increment ID                     |
| source_key  | String(50) | Source JIRA key                       |
| target_key  | String(50) | Target JIRA key                       |
| link_type   | String(50) | blocks, depends on, relates to, etc.  |

### confluence_pages
| Column            | Type       | Description                        |
|-------------------|------------|------------------------------------|
| id                | Integer PK | Auto-increment ID                  |
| page_id           | String(50) | Confluence page ID, unique         |
| title             | String(500)| Page title                         |
| space_key         | String(20) | Confluence space key               |
| content_excerpt   | Text       | First 1000 chars of body text      |
| url               | String(500)| Full URL to page                   |
| linked_work_items | Text       | JIRA keys found in page content    |
| last_updated      | DateTime   | Page last modified date            |
| synced_at         | DateTime   | When synced                        |

### flow_stages
| Column        | Type       | Description                          |
|---------------|------------|--------------------------------------|
| id            | Integer PK | Auto-increment ID                    |
| work_item_key | String(50) | JIRA key reference                   |
| stage_name    | String(50) | Workflow stage name                  |
| entered_at    | DateTime   | When item entered this stage         |
| exited_at     | DateTime   | When item left this stage            |
| duration_days | Float      | Time spent in stage                  |

### sync_logs
| Column        | Type       | Description                          |
|---------------|------------|--------------------------------------|
| id            | Integer PK | Auto-increment ID                    |
| source        | String(20) | jira, confluence, mock               |
| status        | String(20) | success, error, running              |
| items_synced  | Integer    | Count of items synced                |
| error_message | Text       | Error details if failed              |
| started_at    | DateTime   | Sync start time                      |
| completed_at  | DateTime   | Sync completion time                 |

## Workflow Stage Mapping

Configurable mapping from JIRA statuses to delivery stages:

| Stage    | Example JIRA Statuses                              |
|----------|-----------------------------------------------------|
| Intake   | Open, New, To Do, Backlog                           |
| Planning | In Planning, Refinement, Ready                      |
| Build    | In Progress, In Development, Coding                 |
| Review   | In Review, Code Review, Peer Review                 |
| Test     | In QA, Testing, In Test, QA                         |
| Deploy   | Ready for Deploy, Deploying, In Staging             |
| Done     | Done, Closed, Resolved, Released                    |

## Risk Scoring Model

Transparent, rule-based scoring (0-100):

| Factor                    | Weight | Trigger                            |
|---------------------------|--------|------------------------------------|
| Overdue                   | 30     | Past due date                      |
| Blocked                   | 25     | Status contains "block"            |
| Status stagnation         | 20     | No update in >14 days              |
| No assignee               | 10     | Assignee is null                   |
| No due date               | 5      | Due date is null                   |
| High priority not started | 10     | Critical/High + Backlog/To Do      |

Severity labels: Critical (≥60), High (≥40), Medium (≥20), Low (<20)
