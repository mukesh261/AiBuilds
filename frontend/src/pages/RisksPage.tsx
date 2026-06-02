import { useEffect, useState } from "react";
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend, BarChart, Bar, XAxis, YAxis } from "recharts";
import { fetchRisks } from "../services/api";
import type { Filters, RiskSummary, RiskItem } from "../types";
import FilterBar from "../components/FilterBar";

const SEVERITY_COLORS = { critical: "#ef4444", high: "#f59e0b", medium: "#3b82f6" };

function RiskTable({ title, items, color }: { title: string; items: RiskItem[]; color: string }) {
  if (items.length === 0) return null;
  return (
    <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0", marginBottom: 20 }}>
      <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 12, color }}>
        {title} ({items.length})
      </h3>
      <div style={{ maxHeight: 300, overflow: "auto" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ borderBottom: "2px solid #e2e8f0", position: "sticky", top: 0, background: "#fff" }}>
              <th style={{ textAlign: "left", padding: "8px 12px" }}>Key</th>
              <th style={{ textAlign: "left", padding: "8px 12px" }}>Summary</th>
              <th style={{ textAlign: "left", padding: "8px 12px" }}>Score</th>
              <th style={{ textAlign: "left", padding: "8px 12px" }}>Factors</th>
              <th style={{ textAlign: "left", padding: "8px 12px" }}>Status</th>
              <th style={{ textAlign: "left", padding: "8px 12px" }}>Assignee</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.jira_key} style={{ borderBottom: "1px solid #f1f5f9" }}>
                <td style={{ padding: "8px 12px", fontFamily: "monospace", fontWeight: 600 }}>{item.jira_key}</td>
                <td style={{ padding: "8px 12px", maxWidth: 250, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {item.summary}
                </td>
                <td style={{ padding: "8px 12px" }}>
                  <span style={{
                    background: color + "20",
                    color,
                    padding: "2px 8px",
                    borderRadius: 10,
                    fontWeight: 600,
                    fontSize: 12,
                  }}>
                    {item.risk_score}
                  </span>
                </td>
                <td style={{ padding: "8px 12px" }}>
                  {item.risk_factors.map((f) => (
                    <span key={f} style={{
                      background: "#f1f5f9",
                      padding: "2px 6px",
                      borderRadius: 4,
                      fontSize: 11,
                      marginRight: 4,
                      display: "inline-block",
                      marginBottom: 2,
                    }}>
                      {f}
                    </span>
                  ))}
                </td>
                <td style={{ padding: "8px 12px" }}>{item.status}</td>
                <td style={{ padding: "8px 12px", color: item.assignee ? "#1e293b" : "#ef4444" }}>
                  {item.assignee || "Unassigned"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function RisksPage() {
  const [risks, setRisks] = useState<RiskSummary | null>(null);
  const [filters, setFilters] = useState<Filters>({});

  useEffect(() => {
    fetchRisks(filters).then(setRisks);
  }, [filters]);

  if (!risks) return <div style={{ padding: 40 }}>Loading...</div>;

  const severityData = [
    { name: "Critical", value: risks.critical.length, color: SEVERITY_COLORS.critical },
    { name: "High", value: risks.high.length, color: SEVERITY_COLORS.high },
    { name: "Medium", value: risks.medium.length, color: SEVERITY_COLORS.medium },
  ].filter((d) => d.value > 0);

  const teamData = Object.entries(risks.risk_by_team).map(([name, value]) => ({ name, value }));

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 20 }}>Risk Dashboard</h1>
      <FilterBar filters={filters} onChange={setFilters} />

      <div style={{
        background: risks.critical.length > 0 ? "#fef2f2" : "#f0fdf4",
        border: `1px solid ${risks.critical.length > 0 ? "#ef4444" : "#10b981"}`,
        borderRadius: 10,
        padding: "16px 24px",
        marginBottom: 24,
        fontSize: 15,
      }}>
        <strong>{risks.total_at_risk}</strong> items at risk —{" "}
        <span style={{ color: "#ef4444" }}>{risks.critical.length} critical</span>,{" "}
        <span style={{ color: "#f59e0b" }}>{risks.high.length} high</span>,{" "}
        <span style={{ color: "#3b82f6" }}>{risks.medium.length} medium</span>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 24 }}>
        <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0" }}>
          <h3 style={{ marginBottom: 16, fontSize: 15, fontWeight: 600 }}>Risk by Severity</h3>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={severityData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label>
                {severityData.map((d, i) => <Cell key={i} fill={d.color} />)}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0" }}>
          <h3 style={{ marginBottom: 16, fontSize: 15, fontWeight: 600 }}>Risk by Team</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={teamData}>
              <XAxis dataKey="name" fontSize={12} />
              <YAxis fontSize={12} />
              <Tooltip />
              <Bar dataKey="value" fill="#ef4444" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <RiskTable title="Critical Risk" items={risks.critical} color={SEVERITY_COLORS.critical} />
      <RiskTable title="High Risk" items={risks.high} color={SEVERITY_COLORS.high} />
      <RiskTable title="Medium Risk" items={risks.medium} color={SEVERITY_COLORS.medium} />
    </div>
  );
}
