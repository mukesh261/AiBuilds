import { useEffect, useState } from "react";
import { fetchDependencies } from "../services/api";
import type { DependencyGraph, Filters } from "../types";
import FilterBar from "../components/FilterBar";

export default function DependenciesPage() {
  const [graph, setGraph] = useState<DependencyGraph | null>(null);
  const [filters, setFilters] = useState<Filters>({});

  useEffect(() => {
    fetchDependencies(filters).then(setGraph);
  }, [filters]);

  if (!graph) return <div style={{ padding: 40 }}>Loading...</div>;

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 20 }}>Dependency Analysis</h1>
      <FilterBar filters={filters} onChange={setFilters} />

      {/* Summary stats */}
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 24 }}>
        <div style={{ background: "#fff", borderRadius: 10, padding: "16px 24px", border: "1px solid #e2e8f0", flex: 1 }}>
          <div style={{ color: "#64748b", fontSize: 13 }}>Total Nodes</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: "#3b82f6" }}>{graph.nodes.length}</div>
        </div>
        <div style={{ background: "#fff", borderRadius: 10, padding: "16px 24px", border: "1px solid #e2e8f0", flex: 1 }}>
          <div style={{ color: "#64748b", fontSize: 13 }}>Total Links</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: "#8b5cf6" }}>{graph.edges.length}</div>
        </div>
        <div style={{ background: "#fff", borderRadius: 10, padding: "16px 24px", border: "1px solid #e2e8f0", flex: 1 }}>
          <div style={{ color: "#64748b", fontSize: 13 }}>Blocked Chains</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: "#ef4444" }}>{graph.blocked_chains.length}</div>
        </div>
        <div style={{ background: "#fff", borderRadius: 10, padding: "16px 24px", border: "1px solid #e2e8f0", flex: 1 }}>
          <div style={{ color: "#64748b", fontSize: 13 }}>Cross-Team Deps</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: "#f59e0b" }}>{graph.cross_team_deps.length}</div>
        </div>
        <div style={{ background: "#fff", borderRadius: 10, padding: "16px 24px", border: "1px solid #e2e8f0", flex: 1 }}>
          <div style={{ color: "#64748b", fontSize: 13 }}>Orphaned Deps</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: "#94a3b8" }}>{graph.orphaned_deps.length}</div>
        </div>
      </div>

      {/* Blocked chains */}
      {graph.blocked_chains.length > 0 && (
        <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0", marginBottom: 24 }}>
          <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16, color: "#ef4444" }}>Blocked Chains</h3>
          {graph.blocked_chains.map((chain, i) => (
            <div key={i} style={{
              display: "flex",
              gap: 8,
              alignItems: "center",
              padding: "8px 12px",
              background: "#fef2f2",
              borderRadius: 6,
              marginBottom: 8,
              flexWrap: "wrap",
            }}>
              {chain.map((key, j) => (
                <span key={key}>
                  <span style={{
                    fontFamily: "monospace",
                    fontSize: 13,
                    background: "#fee2e2",
                    padding: "2px 8px",
                    borderRadius: 4,
                  }}>
                    {key}
                  </span>
                  {j < chain.length - 1 && <span style={{ margin: "0 4px", color: "#ef4444" }}> → </span>}
                </span>
              ))}
            </div>
          ))}
        </div>
      )}

      {/* Cross-team dependencies */}
      {graph.cross_team_deps.length > 0 && (
        <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0", marginBottom: 24 }}>
          <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16, color: "#f59e0b" }}>Cross-Team Dependencies</h3>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ borderBottom: "2px solid #e2e8f0" }}>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Source</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Source Team</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Link</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Target</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Target Team</th>
              </tr>
            </thead>
            <tbody>
              {graph.cross_team_deps.map((dep, i) => (
                <tr key={i} style={{ borderBottom: "1px solid #f1f5f9" }}>
                  <td style={{ padding: "8px 12px", fontFamily: "monospace" }}>{dep.source_key}</td>
                  <td style={{ padding: "8px 12px" }}>{dep.source_team}</td>
                  <td style={{ padding: "8px 12px", color: "#64748b" }}>{dep.link_type}</td>
                  <td style={{ padding: "8px 12px", fontFamily: "monospace" }}>{dep.target_key}</td>
                  <td style={{ padding: "8px 12px" }}>{dep.target_team}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Dependency edges table */}
      <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0" }}>
        <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16 }}>All Dependencies ({graph.edges.length})</h3>
        <div style={{ maxHeight: 400, overflow: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ borderBottom: "2px solid #e2e8f0", position: "sticky", top: 0, background: "#fff" }}>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Source</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Link Type</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Target</th>
              </tr>
            </thead>
            <tbody>
              {graph.edges.map((edge, i) => (
                <tr key={i} style={{ borderBottom: "1px solid #f1f5f9" }}>
                  <td style={{ padding: "8px 12px", fontFamily: "monospace" }}>{edge.source}</td>
                  <td style={{ padding: "8px 12px", color: "#64748b" }}>{edge.link_type}</td>
                  <td style={{ padding: "8px 12px", fontFamily: "monospace" }}>{edge.target}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
