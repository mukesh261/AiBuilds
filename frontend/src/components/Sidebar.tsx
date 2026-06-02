import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  GitBranch,
  Network,
  AlertTriangle,
  FileText,
  RefreshCw,
} from "lucide-react";

const links = [
  { to: "/", label: "Overview", icon: <LayoutDashboard size={18} /> },
  { to: "/flow", label: "Flow View", icon: <GitBranch size={18} /> },
  { to: "/dependencies", label: "Dependencies", icon: <Network size={18} /> },
  { to: "/risks", label: "Risks", icon: <AlertTriangle size={18} /> },
  { to: "/confluence", label: "Confluence", icon: <FileText size={18} /> },
  { to: "/sync", label: "Sync", icon: <RefreshCw size={18} /> },
];

export default function Sidebar() {
  return (
    <nav style={{
      width: 220,
      background: "#1e293b",
      color: "#e2e8f0",
      display: "flex",
      flexDirection: "column",
      padding: "20px 0",
      flexShrink: 0,
      height: "100vh",
      position: "sticky",
      top: 0,
    }}>
      <div style={{
        padding: "0 20px 24px",
        fontSize: 18,
        fontWeight: 700,
        borderBottom: "1px solid #334155",
        marginBottom: 12,
        letterSpacing: -0.5,
      }}>
        Delivery Monitor
      </div>
      {links.map((l) => (
        <NavLink
          key={l.to}
          to={l.to}
          style={({ isActive }) => ({
            display: "flex",
            alignItems: "center",
            gap: 10,
            padding: "10px 20px",
            color: isActive ? "#fff" : "#94a3b8",
            background: isActive ? "#334155" : "transparent",
            textDecoration: "none",
            fontSize: 14,
            fontWeight: isActive ? 600 : 400,
            borderLeft: isActive ? "3px solid #3b82f6" : "3px solid transparent",
            transition: "all 0.15s",
          })}
        >
          {l.icon}
          {l.label}
        </NavLink>
      ))}
    </nav>
  );
}
