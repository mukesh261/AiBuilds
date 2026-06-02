import axios from "axios";
import type {
  ConfluencePage,
  DashboardOverview,
  DependencyGraph,
  FilterOptions,
  Filters,
  FlowView,
  ProgressMetrics,
  RiskSummary,
  WorkItem,
} from "../types";

const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
});

function filterParams(f: Filters): Record<string, string> {
  const params: Record<string, string> = {};
  if (f.project) params.project = f.project;
  if (f.team) params.team = f.team;
  if (f.sprint) params.sprint = f.sprint;
  if (f.release) params.release = f.release;
  if (f.assignee) params.assignee = f.assignee;
  return params;
}

export async function fetchOverview(f: Filters = {}): Promise<DashboardOverview> {
  const { data } = await API.get("/api/dashboard/overview", { params: filterParams(f) });
  return data;
}

export async function fetchProgress(groupBy: string, f: Filters = {}): Promise<ProgressMetrics> {
  const { data } = await API.get("/api/dashboard/progress", {
    params: { group_by: groupBy, ...filterParams(f) },
  });
  return data;
}

export async function fetchFilters(): Promise<FilterOptions> {
  const { data } = await API.get("/api/dashboard/filters");
  return data;
}

export async function fetchFlow(f: Filters = {}): Promise<FlowView> {
  const { data } = await API.get("/api/flow/", { params: filterParams(f) });
  return data;
}

export async function fetchDependencies(f: Filters = {}): Promise<DependencyGraph> {
  const { data } = await API.get("/api/dependencies/", { params: filterParams(f) });
  return data;
}

export async function fetchRisks(f: Filters = {}): Promise<RiskSummary> {
  const { data } = await API.get("/api/risks/", { params: filterParams(f) });
  return data;
}

export async function fetchWorkItems(f: Filters = {}): Promise<WorkItem[]> {
  const { data } = await API.get("/api/work-items", { params: filterParams(f) });
  return data;
}

export async function fetchConfluencePages(): Promise<ConfluencePage[]> {
  const { data } = await API.get("/api/confluence-pages");
  return data;
}

export async function triggerSync(): Promise<{ results: unknown[] }> {
  const { data } = await API.post("/api/sync/all");
  return data;
}

export async function fetchSyncStatus(): Promise<unknown> {
  const { data } = await API.get("/api/sync/status");
  return data;
}
