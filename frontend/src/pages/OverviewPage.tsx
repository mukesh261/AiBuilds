import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import { Package, CheckCircle, AlertTriangle, Ban } from "lucide-react";
import { fetchOverview, fetchProgress } from "../services/api";
import type { DashboardOverview, Filters, ProgressGroup } from "../types";
import FilterBar from "../components/FilterBar";
import StatCard from "../components/StatCard";

const COLORS = ["#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899", "#06b6d4", "#84cc16"];

export default function OverviewPage() {
  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [progress, setProgress] = useState<ProgressGroup[]>([]);
  const [filters, setFilters] = useState<Filters>({});
  const [groupBy, setGroupBy] = useState("team");

  useEffect(() => {
    fetchOverview(filters).then(setOverview);
    fetchProgress(groupBy, filters).then((d) => setProgress(d.groups));
  }, [filters, groupBy]);

  if (!overview) return <div style={{ padding: 40 }}>Loading...</div>;

  const statusData = Object.entries(overview.by_status).map(([name, value]) => ({ name, value }));
  const typeData = Object.entries(overview.by_type).map(([name, value]) => ({ name, value }));
  const stageData = Object.entries(overview.by_flow_stage).map(([name, value]) => ({ name, value }));

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 20 }}>Dashboard Overview</h1>
      <FilterBar filters={filters} onChange={setFilters} />

      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 28 }}>
        <StatCard label="Total Items" value={overview.total_items} icon={<Package size={20} />} color="#3b82f6" />
        <StatCard label="Completion Rate" value={`${overview.completion_rate}%`} icon={<CheckCircle size={20} />} color="#10b981" />
        <StatCard label="At Risk" value={overview.at_risk_count} icon={<AlertTriangle size={20} />} color="#f59e0b" />
        <StatCard label="Blocked" value={overview.blocked_count} icon={<Ban size={20} />} color="#ef4444" />
        <StatCard
          label="Avg Cycle Time"
          value={overview.avg_cycle_time_days ? `${overview.avg_cycle_time_days}d` : "N/A"}
          color="#8b5cf6"
        />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 28 }}>
        <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0" }}>
          <h3 style={{ marginBottom: 16, fontSize: 15, fontWeight: 600 }}>Status Distribution</h3>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={statusData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={100} label>
                {statusData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0" }}>
          <h3 style={{ marginBottom: 16, fontSize: 15, fontWeight: 600 }}>By Issue Type</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={typeData}>
              <XAxis dataKey="name" fontSize={12} />
              <YAxis fontSize={12} />
              <Tooltip />
              <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0", marginBottom: 28 }}>
        <h3 style={{ marginBottom: 16, fontSize: 15, fontWeight: 600 }}>Flow Stage Distribution</h3>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={stageData}>
            <XAxis dataKey="name" fontSize={12} />
            <YAxis fontSize={12} />
            <Tooltip />
            <Bar dataKey="value" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
          <h3 style={{ fontSize: 15, fontWeight: 600 }}>Progress by Group</h3>
          <select
            value={groupBy}
            onChange={(e) => setGroupBy(e.target.value)}
            style={{ padding: "4px 10px", borderRadius: 6, border: "1px solid #e2e8f0", fontSize: 13 }}
          >
            {["team", "epic", "sprint", "release", "assignee"].map((g) => (
              <option key={g} value={g}>{g.charAt(0).toUpperCase() + g.slice(1)}</option>
            ))}
          </select>
        </div>
        <ResponsiveContainer width="100%" height={Math.max(200, progress.length * 40)}>
          <BarChart data={progress} layout="vertical">
            <XAxis type="number" domain={[0, 100]} fontSize={12} />
            <YAxis dataKey="name" type="category" width={180} fontSize={11} />
            <Tooltip formatter={(v) => `${v}%`} />
            <Bar dataKey="completion_pct" fill="#10b981" radius={[0, 4, 4, 0]} name="Completion %" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
