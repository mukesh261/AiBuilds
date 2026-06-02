# Solution Architecture

## Overview

The Delivery Flow Monitor is an Azure-native application that connects to JIRA and Confluence APIs to ingest, correlate, and visualize end-to-end delivery data across work items.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    React Frontend                        │
│   Overview │ Flow View │ Dependencies │ Risks │ Sync    │
└───────────────────────┬─────────────────────────────────┘
                        │ REST API (JSON)
┌───────────────────────┴─────────────────────────────────┐
│                  FastAPI Backend                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────┐  │
│  │Dashboard │ │Flow      │ │Dependency│ │Risk       │  │
│  │API       │ │API       │ │API       │ │API        │  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └─────┬─────┘  │
│       │             │            │              │        │
│  ┌────┴─────────────┴────────────┴──────────────┴─────┐ │
│  │              Service Layer                          │ │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐           │ │
│  │  │Flow      │ │Dependency│ │Risk      │           │ │
│  │  │Engine    │ │Engine    │ │Engine    │           │ │
│  │  └──────────┘ └──────────┘ └──────────┘           │ │
│  │  ┌────────────────────────────────────┐            │ │
│  │  │       Ingestion Service            │            │ │
│  │  └──────────┬─────────────┬───────────┘            │ │
│  └─────────────┼─────────────┼────────────────────────┘ │
│           ┌────┴────┐  ┌─────┴─────┐                    │
│           │JIRA     │  │Confluence │                    │
│           │Connector│  │Connector  │                    │
│           └────┬────┘  └─────┬─────┘                    │
└────────────────┼─────────────┼──────────────────────────┘
                 │             │
        ┌────────┴────┐ ┌─────┴──────┐
        │ JIRA Cloud  │ │ Confluence │
        │ REST API    │ │ REST API   │
        └─────────────┘ └────────────┘
```

## Technology Stack

| Component      | Technology           | Justification                                    |
|----------------|----------------------|--------------------------------------------------|
| Backend        | Python + FastAPI     | Fast async framework, auto-generated OpenAPI docs |
| Frontend       | React + TypeScript   | Component-based UI with type safety              |
| Database       | SQLite (MVP) → Azure PostgreSQL | Zero-config local, easy migration to Azure |
| Charts         | Recharts             | React-native charting, declarative API           |
| HTTP Client    | httpx                | Async-capable, modern Python HTTP client         |
| ORM            | SQLAlchemy 2.0       | Mature Python ORM with type support              |

## Azure Deployment Architecture

```
┌─────────────────────────────────────────────────┐
│                 Azure Cloud                      │
│  ┌──────────────┐    ┌──────────────────────┐   │
│  │ Azure App    │    │ Azure Static Web Apps│   │
│  │ Service      │    │ (React Frontend)     │   │
│  │ (FastAPI)    │    │                      │   │
│  └──────┬───────┘    └──────────────────────┘   │
│         │                                        │
│  ┌──────┴───────┐    ┌──────────────────────┐   │
│  │ Azure        │    │ Azure Key Vault      │   │
│  │ PostgreSQL   │    │ (Secrets)            │   │
│  └──────────────┘    └──────────────────────┘   │
│                                                  │
│  ┌──────────────────────────────────────────┐   │
│  │ Azure Functions (Optional: scheduled sync)│   │
│  └──────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
```

## Data Flow

1. **Ingestion**: JIRA/Confluence connectors pull data via REST APIs
2. **Normalization**: Raw API data is normalized into a unified data model
3. **Enrichment**: Flow engine maps statuses to workflow stages; Risk engine scores items
4. **Storage**: Normalized data stored in relational database
5. **Querying**: API layer serves filtered, aggregated data to frontend
6. **Visualization**: React dashboards render charts, tables, and flow views

## Database Choice: SQLite → Azure PostgreSQL

**MVP (Local)**: SQLite provides zero-configuration setup, file-based storage, and is perfect for development.

**Production (Azure)**: Azure Database for PostgreSQL offers:
- Managed service with automatic backups
- Horizontal read replicas for dashboard query load
- Built-in security and compliance
- Connection via Azure AD authentication

Migration path: Change `DATABASE_URL` from `sqlite:///./delivery_monitor.db` to `postgresql://...` — SQLAlchemy handles the rest.
