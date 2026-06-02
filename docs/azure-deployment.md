# Azure Deployment Guide

## Prerequisites

- Azure CLI installed and authenticated (`az login`)
- Azure subscription with permissions to create resources
- Docker installed (for container-based deployment)

## Step 1: Create Azure Resources

```bash
# Set variables
RESOURCE_GROUP="delivery-monitor-rg"
LOCATION="eastus"
APP_NAME="delivery-monitor"

# Create resource group
az group create --name $RESOURCE_GROUP --location $LOCATION

# Create Azure Database for PostgreSQL
az postgres flexible-server create \
  --resource-group $RESOURCE_GROUP \
  --name ${APP_NAME}-db \
  --location $LOCATION \
  --admin-user dbadmin \
  --admin-password <YOUR_DB_PASSWORD> \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32

# Create database
az postgres flexible-server db create \
  --resource-group $RESOURCE_GROUP \
  --server-name ${APP_NAME}-db \
  --database-name delivery_monitor
```

## Step 2: Deploy Backend (Azure App Service)

```bash
# Create App Service plan
az appservice plan create \
  --name ${APP_NAME}-plan \
  --resource-group $RESOURCE_GROUP \
  --sku B1 \
  --is-linux

# Create web app
az webapp create \
  --resource-group $RESOURCE_GROUP \
  --plan ${APP_NAME}-plan \
  --name ${APP_NAME}-api \
  --runtime "PYTHON:3.12"

# Configure environment variables
az webapp config appsettings set \
  --resource-group $RESOURCE_GROUP \
  --name ${APP_NAME}-api \
  --settings \
    DATABASE_URL="postgresql://dbadmin:<PASSWORD>@${APP_NAME}-db.postgres.database.azure.com:5432/delivery_monitor" \
    USE_MOCK_DATA="false" \
    JIRA_BASE_URL="https://your-domain.atlassian.net" \
    JIRA_EMAIL="your-email@company.com" \
    JIRA_API_TOKEN="<YOUR_JIRA_TOKEN>" \
    JIRA_PROJECTS="PROJ" \
    CONFLUENCE_BASE_URL="https://your-domain.atlassian.net" \
    CONFLUENCE_EMAIL="your-email@company.com" \
    CONFLUENCE_API_TOKEN="<YOUR_CONFLUENCE_TOKEN>" \
    CONFLUENCE_SPACES="ENG,OPS" \
    CORS_ORIGINS="https://${APP_NAME}-frontend.azurestaticapps.net"

# Deploy backend code
cd backend
az webapp up \
  --resource-group $RESOURCE_GROUP \
  --name ${APP_NAME}-api \
  --runtime "PYTHON:3.12"
```

## Step 3: Deploy Frontend (Azure Static Web Apps)

```bash
cd frontend

# Build the frontend
npm install
VITE_API_URL="https://${APP_NAME}-api.azurewebsites.net" npm run build

# Create Static Web App
az staticwebapp create \
  --name ${APP_NAME}-frontend \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION \
  --source ./dist

# Or deploy via GitHub Actions (recommended):
# Link your GitHub repo to Azure Static Web Apps in the Azure Portal
```

## Step 4: Configure Networking

```bash
# Allow App Service to connect to PostgreSQL
az postgres flexible-server firewall-rule create \
  --resource-group $RESOURCE_GROUP \
  --name ${APP_NAME}-db \
  --rule-name allow-azure \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0
```

## Step 5: Set Up Scheduled Sync (Optional)

For periodic data sync, create an Azure Function or use a cron-based approach:

```bash
# Using Azure Functions (Timer trigger)
# Create a function app that calls POST /api/sync/all on a schedule
az functionapp create \
  --resource-group $RESOURCE_GROUP \
  --consumption-plan-location $LOCATION \
  --runtime python \
  --runtime-version 3.12 \
  --functions-version 4 \
  --name ${APP_NAME}-sync \
  --storage-account ${APP_NAME}storage
```

## Alternative: Container-Based Deployment

### Dockerfile for Backend

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Deploy to Azure Container Apps

```bash
# Build and push container
az acr create --resource-group $RESOURCE_GROUP --name ${APP_NAME}acr --sku Basic
az acr build --registry ${APP_NAME}acr --image delivery-monitor:latest ./backend

# Create Container App
az containerapp create \
  --name ${APP_NAME}-api \
  --resource-group $RESOURCE_GROUP \
  --image ${APP_NAME}acr.azurecr.io/delivery-monitor:latest \
  --target-port 8000 \
  --ingress external
```

## Cost Estimate (MVP)

| Resource                    | SKU           | Est. Monthly |
|-----------------------------|---------------|-------------|
| App Service (Backend)       | B1 Basic      | ~$13        |
| PostgreSQL Flexible Server  | Burstable B1ms| ~$12        |
| Static Web Apps (Frontend)  | Free          | $0          |
| **Total**                   |               | **~$25/mo** |
