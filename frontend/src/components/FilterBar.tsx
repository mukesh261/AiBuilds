import { useEffect, useState } from "react";
import { fetchFilters } from "../services/api";
import type { FilterOptions, Filters } from "../types";

interface Props {
  filters: Filters;
  onChange: (f: Filters) => void;
}

export default function FilterBar({ filters, onChange }: Props) {
  const [options, setOptions] = useState<FilterOptions | null>(null);

  useEffect(() => {
    fetchFilters().then(setOptions);
  }, []);

  if (!options) return null;

  const select = (
    label: string,
    key: keyof Filters,
    values: string[],
  ) => (
    <label key={key} style={{ display: "flex", flexDirection: "column", gap: 4, fontSize: 13 }}>
      <span style={{ fontWeight: 600, color: "#64748b" }}>{label}</span>
      <select
        value={filters[key] || ""}
        onChange={(e) => onChange({ ...filters, [key]: e.target.value || undefined })}
        style={{
          padding: "6px 10px",
          borderRadius: 6,
          border: "1px solid #e2e8f0",
          fontSize: 13,
          background: "#fff",
          minWidth: 140,
        }}
      >
        <option value="">All</option>
        {values.map((v) => (
          <option key={v} value={v}>{v}</option>
        ))}
      </select>
    </label>
  );

  return (
    <div style={{
      display: "flex",
      gap: 16,
      flexWrap: "wrap",
      padding: "12px 20px",
      background: "#f8fafc",
      borderRadius: 8,
      border: "1px solid #e2e8f0",
      marginBottom: 20,
      alignItems: "flex-end",
    }}>
      {select("Project", "project", options.projects)}
      {select("Team", "team", options.teams)}
      {select("Sprint", "sprint", options.sprints)}
      {select("Release", "release", options.releases)}
      {select("Assignee", "assignee", options.assignees)}
      <button
        onClick={() => onChange({})}
        style={{
          padding: "6px 16px",
          borderRadius: 6,
          border: "1px solid #e2e8f0",
          background: "#fff",
          cursor: "pointer",
          fontSize: 13,
          height: 34,
          alignSelf: "flex-end",
        }}
      >
        Clear
      </button>
    </div>
  );
}
