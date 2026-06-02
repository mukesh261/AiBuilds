export interface WorkItem {
  jira_key: string;
  project_key: string;
  summary: string;
  description: string | null;
  issue_type: string;
  status: string;
  priority: string | null;
  assignee: string | null;
  reporter: string | null;
  team: string | null;
  sprint: string | null;
  release: string | null;
  parent_key: string | null;
  story_points: number | null;
  labels: string | null;
  due_date: string | null;
  created_at: string | null;
  updated_at: string | null;
  resolution_date: string | null;
  flow_stage: string | null;
  risk_score: number;
  risk_factors: string | null;
}

export interface DashboardOverview {
  total_items: number;
  by_status: Record<string, number>;
  by_type: Record<string, number>;
  by_priority: Record<string, number>;
  by_team: Record<string, number>;
  by_flow_stage: Record<string, number>;
  completion_rate: number;
  avg_cycle_time_days: number | null;
  at_risk_count: number;
  blocked_count: number;
}

export interface ProgressGroup {
  name: string;
  total: number;
  done: number;
  in_progress: number;
  at_risk: number;
  story_points: number;
  completion_pct: number;
}

export interface ProgressMetrics {
  group_by: string;
  groups: ProgressGroup[];
}

export interface FlowStage {
  stage: string;
  count: number;
  avg_days: number | null;
  items: string[];
}

export interface FlowView {
  stages: FlowStage[];
  stage_order: string[];
  bottleneck_stage: string | null;
}

export interface DependencyNode {
  key: string;
  summary: string;
  status: string;
  issue_type: string;
  team: string | null;
}

export interface DependencyEdge {
  source: string;
  target: string;
  link_type: string;
}

export interface DependencyGraph {
  nodes: DependencyNode[];
  edges: DependencyEdge[];
  blocked_chains: string[][];
  cross_team_deps: CrossTeamDep[];
  orphaned_deps: string[];
}

export interface CrossTeamDep {
  source_key: string;
  source_team: string;
  target_key: string;
  target_team: string;
  link_type: string;
}

export interface RiskItem {
  jira_key: string;
  summary: string;
  risk_score: number;
  risk_factors: string[];
  status: string;
  assignee: string | null;
  due_date: string | null;
  issue_type: string;
}

export interface RiskSummary {
  total_at_risk: number;
  critical: RiskItem[];
  high: RiskItem[];
  medium: RiskItem[];
  risk_by_type: Record<string, number>;
  risk_by_team: Record<string, number>;
}

export interface FilterOptions {
  projects: string[];
  teams: string[];
  sprints: string[];
  releases: string[];
  assignees: string[];
  issue_types: string[];
  statuses: string[];
}

export interface Filters {
  project?: string;
  team?: string;
  sprint?: string;
  release?: string;
  assignee?: string;
}

export interface ConfluencePage {
  page_id: string;
  title: string;
  space_key: string;
  content_excerpt: string | null;
  url: string | null;
  linked_work_items: string | null;
  last_updated: string | null;
}
