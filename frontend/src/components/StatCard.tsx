import type { ReactNode } from "react";

interface Props {
  label: string;
  value: string | number;
  icon?: ReactNode;
  color?: string;
}

export default function StatCard({ label, value, icon, color = "#3b82f6" }: Props) {
  return (
    <div style={{
      background: "#fff",
      borderRadius: 10,
      padding: "20px 24px",
      border: "1px solid #e2e8f0",
      minWidth: 180,
      flex: 1,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
        {icon && <span style={{ color }}>{icon}</span>}
        <span style={{ color: "#64748b", fontSize: 13, fontWeight: 500 }}>{label}</span>
      </div>
      <div style={{ fontSize: 28, fontWeight: 700, color }}>{value}</div>
    </div>
  );
}
