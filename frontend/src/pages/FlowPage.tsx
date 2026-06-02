import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { fetchFlow } from "../services/api";
import type { Filters, FlowView } from "../types";
import FilterBar from "../components/FilterBar";

const STAGE_COLORS: Record<string, string> = {
  Intake: "#94a3b8",
  Planning: "#a78bfa",
  Build: "#3b82f6",
  Review: "#f59e0b",
  Test: "#06b6d4",
  Deploy: "#f97316",
  Done: "#10b981",
};

export default function FlowPage() {
  const [flow, setFlow] = useState<FlowView | null>(null);
  const [filters, setFilters] = useState<Filters>({});

  useEffect(() => {
    fetchFlow(filters).then(setFlow);
  }, [filters]);

  if (!flow) return <div style={{ padding: 40 }}>Loading...</div>;

  const chartData = flow.stages.map((s) => ({
    name: s.stage,
    count: s.count,
    color: STAGE_COLORS[s.stage] || "#64748b",
  }));

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 20 }}>End-to-End Flow View</h1>
      <FilterBar filters={filters} onChange={setFilters} />

      {flow.bottleneck_stage && (
        <div style={{
          background: "#fef3c7",
          border: "1px solid #f59e0b",
          borderRadius: 8,
          padding: "12px 20px",
          marginBottom: 20,
          fontSize: 14,
          color: "#92400e",
        }}>
          <strong>Bottleneck detected:</strong> {flow.bottleneck_stage} stage has the most active items.
        </div>
      )}

      {/* Flow pipeline visualization */}
      <div style={{
        display: "flex",
        gap: 12,
        marginBottom: 28,
        overflowX: "auto",
        padding: "4px 0",
      }}>
        {flow.stages.map((stage, i) => (
          <div
            key={stage.stage}
            style={{
              flex: 1,
              minWidth: 120,
              background: "#fff",
              borderRadius: 10,
              border: `2px solid ${STAGE_COLORS[stage.stage] || "#e2e8f0"}`,
              padding: 16,
              textAlign: "center",
              position: "relative",
              boxShadow: stage.stage === flow.bottleneck_stage ? `0 0 0 3px ${STAGE_COLORS[stage.stage]}40` : "none",
            }}
          >
            <div style={{ fontSize: 12, color: "#64748b", marginBottom: 6, fontWeight: 600 }}>
              {stage.stage}
            </div>
            <div style={{ fontSize: 28, fontWeight: 700, color: STAGE_COLORS[stage.stage] || "#1e293b" }}>
              {stage.count}
            </div>
            <div style={{ fontSize: 11, color: "#94a3b8", marginTop: 4 }}>
              items
            </div>
            {i < flow.stages.length - 1 && (
              <div style={{
                position: "absolute",
                right: -20,
                top: "50%",
                transform: "translateY(-50%)",
                fontSize: 18,
                color: "#cbd5e1",
              }}>
                →
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Bar chart */}
      <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0", marginBottom: 28 }}>
        <h3 style={{ marginBottom: 16, fontSize: 15, fontWeight: 600 }}>Items per Stage</h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={chartData}>
            <XAxis dataKey="name" fontSize={12} />
            <YAxis fontSize={12} />
            <Tooltip />
            <Bar dataKey="count" radius={[4, 4, 0, 0]}>
              {chartData.map((entry, i) => (
                <Cell key={i} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Item lists per stage */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))", gap: 16 }}>
        {flow.stages.filter((s) => s.items.length > 0).map((stage) => (
          <div
            key={stage.stage}
            style={{
              background: "#fff",
              borderRadius: 10,
              padding: 16,
              border: "1px solid #e2e8f0",
            }}
          >
            <h4 style={{
              fontSize: 14,
              fontWeight: 600,
              marginBottom: 10,
              color: STAGE_COLORS[stage.stage] || "#1e293b",
            }}>
              {stage.stage} ({stage.items.length})
            </h4>
            <div style={{ maxHeight: 200, overflow: "auto" }}>
              {stage.items.map((key) => (
                <div
                  key={key}
                  style={{
                    fontSize: 12,
                    padding: "4px 8px",
                    background: "#f8fafc",
                    borderRadius: 4,
                    marginBottom: 4,
                    fontFamily: "monospace",
                  }}
                >
                  {key}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
