from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, dashboard, employees, exports, imports, projects, settings
from app.config import get_settings

app = FastAPI(title="Project Financial Tracking Dashboard", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(settings.router)
app.include_router(imports.router)
app.include_router(employees.router)
app.include_router(projects.router)
app.include_router(dashboard.router)
app.include_router(exports.router)


@app.get("/api/health", tags=["health"])
def health() -> dict:
    return {"status": "ok"}
