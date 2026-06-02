import { useEffect, useState } from "react";
import { triggerSync, fetchSyncStatus } from "../services/api";

interface SyncStatusData {
  work_items_count: number;
  confluence_pages_count: number;
  recent_syncs: {
    source: string;
    status: string;
    items_synced: number;
    started_at: string | null;
    completed_at: string | null;
    error: string | null;
  }[];
}

export default function SyncPage() {
  const [status, setStatus] = useState<SyncStatusData | null>(null);
  const [syncing, setSyncing] = useState(false);
  const [lastResult, setLastResult] = useState<string | null>(null);

  const loadStatus = () => {
    fetchSyncStatus().then((d) => setStatus(d as SyncStatusData));
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const handleSync = async () => {
    setSyncing(true);
    setLastResult(null);
    try {
      const result = await triggerSync();
      setLastResult(JSON.stringify(result, null, 2));
      loadStatus();
    } catch (err) {
      setLastResult(`Error: ${err}`);
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 20 }}>Data Sync</h1>

      <div style={{ display: "flex", gap: 16, marginBottom: 24 }}>
        <div style={{ background: "#fff", borderRadius: 10, padding: "16px 24px", border: "1px solid #e2e8f0", flex: 1 }}>
          <div style={{ color: "#64748b", fontSize: 13 }}>Work Items</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: "#3b82f6" }}>{status?.work_items_count ?? "—"}</div>
        </div>
        <div style={{ background: "#fff", borderRadius: 10, padding: "16px 24px", border: "1px solid #e2e8f0", flex: 1 }}>
          <div style={{ color: "#64748b", fontSize: 13 }}>Confluence Pages</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: "#8b5cf6" }}>{status?.confluence_pages_count ?? "—"}</div>
        </div>
      </div>

      <button
        onClick={handleSync}
        disabled={syncing}
        style={{
          padding: "10px 24px",
          borderRadius: 8,
          border: "none",
          background: syncing ? "#94a3b8" : "#3b82f6",
          color: "#fff",
          fontSize: 14,
          fontWeight: 600,
          cursor: syncing ? "not-allowed" : "pointer",
          marginBottom: 24,
        }}
      >
        {syncing ? "Syncing..." : "Trigger Full Sync"}
      </button>

      {lastResult && (
        <div style={{
          background: "#f8fafc",
          borderRadius: 8,
          padding: 16,
          border: "1px solid #e2e8f0",
          marginBottom: 24,
          fontFamily: "monospace",
          fontSize: 12,
          whiteSpace: "pre-wrap",
        }}>
          {lastResult}
        </div>
      )}

      {status?.recent_syncs && status.recent_syncs.length > 0 && (
        <div style={{ background: "#fff", borderRadius: 10, padding: 20, border: "1px solid #e2e8f0" }}>
          <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16 }}>Recent Syncs</h3>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ borderBottom: "2px solid #e2e8f0" }}>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Source</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Status</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Items</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Started</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Completed</th>
                <th style={{ textAlign: "left", padding: "8px 12px" }}>Error</th>
              </tr>
            </thead>
            <tbody>
              {status.recent_syncs.map((sync, i) => (
                <tr key={i} style={{ borderBottom: "1px solid #f1f5f9" }}>
                  <td style={{ padding: "8px 12px", fontWeight: 600 }}>{sync.source}</td>
                  <td style={{ padding: "8px 12px" }}>
                    <span style={{
                      color: sync.status === "success" ? "#10b981" : sync.status === "error" ? "#ef4444" : "#f59e0b",
                      fontWeight: 600,
                    }}>
                      {sync.status}
                    </span>
                  </td>
                  <td style={{ padding: "8px 12px" }}>{sync.items_synced}</td>
                  <td style={{ padding: "8px 12px", fontSize: 12 }}>
                    {sync.started_at ? new Date(sync.started_at).toLocaleString() : "—"}
                  </td>
                  <td style={{ padding: "8px 12px", fontSize: 12 }}>
                    {sync.completed_at ? new Date(sync.completed_at).toLocaleString() : "—"}
                  </td>
                  <td style={{ padding: "8px 12px", color: "#ef4444", fontSize: 12 }}>{sync.error || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
