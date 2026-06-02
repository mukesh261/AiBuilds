# Delivery Flow Monitor

An Azure-native MVP application that monitors JIRA and Confluence to identify and visualize end-to-end delivery flow across work items, providing dashboards for progress, dependencies, and risks.

## Features

- **JIRA Integration**: Ingests issues, hierarchy, links, statuses, sprints, releases
- **Confluence Enrichment**: Links documentation to delivery initiatives, extracts JIRA references
- **End-to-End Flow View**: Maps work items across configurable workflow stages (Intake → Planning → Build → Review → Test → Deploy → Done)
- **Dependency Analysis**: Identifies blocked chains, cross-team dependencies, orphaned dependencies
- **Risk Dashboard**: Transparent rule-based scoring for overdue, blocked, stagnant, unassigned items
- **Progress Tracking**: Filterable views by epic, sprint, release, team, assignee
- **Mock Data Mode**: Runs fully locally with realistic sample data — no JIRA/Confluence required

## Tech Stack

| Layer     | Technology                          |
|-----------|-------------------------------------|
| Backend   | Python 3.12, FastAPI, SQLAlchemy    |
| Frontend  | React 18, TypeScript, Vite, Recharts|
| Database  | SQLite (local) → Azure PostgreSQL   |
| HTTP      | httpx (API connectors)              |
| Testing   | pytest (87 tests, 82% coverage)     |

## Repository Structure

```
├── backend/
│   ├── app/
│   │   ├── api/             # REST API endpoints
│   │   │   ├── dashboard.py # Overview & progress metrics
│   │   │   ├── flow.py      # Workflow stage distribution
│   │   │   ├── dependencies.py # Dependency graph
│   │   │   ├── risks.py     # Risk scoring & dashboard
│   │   │   ├── ingestion.py # Sync triggers
│   │   │   └── work_items.py# CRUD for items & pages
│   │   ├── connectors/      # External API connectors
│   │   │   ├── jira_connector.py
│   │   │   └── confluence_connector.py
│   │   ├── services/        # Business logic
│   │   │   ├── ingestion.py # Data sync orchestration
│   │   │   ├── flow_engine.py # Status → stage mapping
│   │   │   ├── dependency_engine.py # Graph analysis
│   │   │   └── risk_engine.py # Risk scoring rules
│   │   ├── models/          # SQLAlchemy models & Pydantic schemas
│   │   ├── mock/            # Sample data generator
│   │   ├── config.py        # Environment-based configuration
│   │   ├── database.py      # Database setup
│   │   └── main.py          # FastAPI app entry point
│   ├── tests/               # 87 unit & integration tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── pages/           # Page components
│   │   │   ├── OverviewPage.tsx
│   │   │   ├── FlowPage.tsx
│   │   │   ├── DependenciesPage.tsx
│   │   │   ├── RisksPage.tsx
│   │   │   ├── ConfluencePage.tsx
│   │   │   └── SyncPage.tsx
│   │   ├── components/      # Reusable UI components
│   │   ├── services/api.ts  # API client
│   │   └── types/index.ts   # TypeScript interfaces
│   ├── .env.example
│   └── package.json
├── docs/
│   ├── architecture.md      # System architecture & diagrams
│   ├── data-model.md        # Database schema & risk model
│   └── azure-deployment.md  # Azure deployment guide
└── README.md
```

## Quick Start (Local Development)

### Prerequisites

- **Python 3.12+** ([download](https://python.org/downloads/))
- **Node.js 20+** ([download](https://nodejs.org/))
- **VS Code** (recommended, with Python and ESLint extensions)

### 1. Clone the Repository

```bash
git clone https://github.com/mukesh261/AiBuilds.git
cd AiBuilds
```

### 2. Start the Backend

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Copy env file (defaults work for mock mode)
cp .env.example .env

# Start the server
uvicorn app.main:app --reload --port 8000
```

The backend starts at **http://localhost:8000** with mock data auto-loaded.

### 3. Start the Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

The frontend starts at **http://localhost:5173**.

### 4. Open the App

Navigate to **http://localhost:5173** in your browser. The app loads with realistic mock data showing:
- 44 work items (Epics, Stories, Bugs, Tasks)
- Dependency links with blocked chains
- Risk scores with transparent factor breakdowns
- Confluence documentation pages

## Connecting to Real JIRA & Confluence

1. Edit `backend/.env`:
   ```
   USE_MOCK_DATA=false
   JIRA_BASE_URL=https://your-domain.atlassian.net
   JIRA_EMAIL=your-email@company.com
   JIRA_API_TOKEN=your-api-token
   JIRA_PROJECTS=PROJ1,PROJ2
   CONFLUENCE_BASE_URL=https://your-domain.atlassian.net
   CONFLUENCE_EMAIL=your-email@company.com
   CONFLUENCE_API_TOKEN=your-api-token
   CONFLUENCE_SPACES=ENG,OPS
   ```

2. Generate API tokens at: https://id.atlassian.com/manage-profile/security/api-tokens

3. Restart the backend and trigger a sync via the Sync page or:
   ```bash
   curl -X POST http://localhost:8000/api/sync/all
   ```

## API Reference

| Endpoint                      | Method | Description                       |
|-------------------------------|--------|-----------------------------------|
| `/api/health`                 | GET    | Health check                      |
| `/api/dashboard/overview`     | GET    | Dashboard overview metrics        |
| `/api/dashboard/progress`     | GET    | Progress by group (team/sprint/…) |
| `/api/dashboard/filters`      | GET    | Available filter options          |
| `/api/flow/`                  | GET    | Workflow stage distribution       |
| `/api/dependencies/`          | GET    | Dependency graph + analysis       |
| `/api/risks/`                 | GET    | Risk summary + scored items       |
| `/api/work-items`             | GET    | List work items (filterable)      |
| `/api/work-items/{jira_key}`  | GET    | Single work item details          |
| `/api/confluence-pages`       | GET    | List Confluence pages             |
| `/api/sync/all`               | POST   | Trigger full data sync            |
| `/api/sync/jira`              | POST   | Sync JIRA only                    |
| `/api/sync/confluence`        | POST   | Sync Confluence only              |
| `/api/sync/status`            | GET    | Sync history and counts           |

All list endpoints support query params: `project`, `team`, `sprint`, `release`, `assignee`

### Example API Calls

```bash
# Dashboard overview
curl http://localhost:8000/api/dashboard/overview

# Progress by team
curl "http://localhost:8000/api/dashboard/progress?group_by=team"

# Flow view filtered by sprint
curl "http://localhost:8000/api/flow/?sprint=Sprint%2024"

# Risk summary
curl http://localhost:8000/api/risks/

# Dependencies
curl http://localhost:8000/api/dependencies/

# Trigger sync
curl -X POST http://localhost:8000/api/sync/all
```

## Running Tests

```bash
cd backend
python -m pytest tests/ -v                    # Run all tests
python -m pytest tests/ --cov=app             # With coverage
python -m pytest tests/ --cov=app --cov-report=html  # HTML coverage report
```

**Current: 87 tests, 82% code coverage**

## Risk Scoring Model

Transparent, rule-based scoring (0-100):

| Factor                    | Weight | Trigger                        |
|---------------------------|--------|--------------------------------|
| Overdue                   | 30     | Past due date                  |
| Blocked                   | 25     | Status contains "block"        |
| Status stagnation         | 20     | No update in >14 days          |
| No assignee               | 10     | Assignee field is empty        |
| No due date               | 5      | Due date not set               |
| High priority not started | 10     | Critical/High in Backlog/To Do |

Severity: **Critical** (≥60) · **High** (≥40) · **Medium** (≥20) · **Low** (<20)

## Assumptions & Limitations

### Implemented (MVP)
- Full data ingestion from JIRA and Confluence REST APIs
- Configurable workflow stage mapping
- Rule-based risk scoring with transparent factors
- Dependency graph with blocked chain detection
- Cross-team dependency identification
- Mock data mode for development without API access
- Filter-based views across all dashboards

### Not Yet Implemented (Future)
- Azure AD (Entra ID) authentication
- Real-time WebSocket updates
- Historical trend analysis
- JIRA webhook integration (currently poll-based)
- Flow stage duration tracking (requires changelog API)
- Advanced dependency graph visualization (force-directed graph)
- Azure Functions scheduled sync
- Export to PDF/CSV
- Custom workflow stage configuration via UI
- Multi-project cross-linking

## Azure Deployment

See [docs/azure-deployment.md](docs/azure-deployment.md) for step-by-step Azure deployment instructions.

Estimated cost: **~$25/month** (App Service B1 + PostgreSQL Burstable B1ms + Static Web Apps Free)

## License

MIT
