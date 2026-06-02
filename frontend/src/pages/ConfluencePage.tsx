import { useEffect, useState } from "react";
import { fetchConfluencePages } from "../services/api";
import type { ConfluencePage as ConfluencePageType } from "../types";

export default function ConfluencePageView() {
  const [pages, setPages] = useState<ConfluencePageType[]>([]);

  useEffect(() => {
    fetchConfluencePages().then(setPages);
  }, []);

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 20 }}>Confluence Documentation</h1>
      <p style={{ color: "#64748b", marginBottom: 24, fontSize: 14 }}>
        Pages from Confluence linked to delivery initiatives. Click titles to open in Confluence.
      </p>
      <div style={{ display: "grid", gap: 16 }}>
        {pages.map((page) => (
          <div
            key={page.page_id}
            style={{
              background: "#fff",
              borderRadius: 10,
              padding: 20,
              border: "1px solid #e2e8f0",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 8 }}>
              <a
                href={page.url || "#"}
                target="_blank"
                rel="noopener noreferrer"
                style={{ fontSize: 16, fontWeight: 600, color: "#3b82f6", textDecoration: "none" }}
              >
                {page.title}
              </a>
              <span style={{
                background: "#f1f5f9",
                padding: "2px 10px",
                borderRadius: 10,
                fontSize: 12,
                color: "#64748b",
              }}>
                {page.space_key}
              </span>
            </div>
            {page.content_excerpt && (
              <p style={{ color: "#475569", fontSize: 13, marginBottom: 10, lineHeight: 1.5 }}>
                {page.content_excerpt}
              </p>
            )}
            {page.linked_work_items && (
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                <span style={{ fontSize: 12, color: "#64748b", marginRight: 4 }}>Linked:</span>
                {page.linked_work_items.split(",").map((key) => (
                  <span
                    key={key}
                    style={{
                      fontFamily: "monospace",
                      fontSize: 11,
                      background: "#eff6ff",
                      color: "#3b82f6",
                      padding: "2px 6px",
                      borderRadius: 4,
                    }}
                  >
                    {key}
                  </span>
                ))}
              </div>
            )}
            {page.last_updated && (
              <div style={{ fontSize: 11, color: "#94a3b8", marginTop: 8 }}>
                Updated: {new Date(page.last_updated).toLocaleDateString()}
              </div>
            )}
          </div>
        ))}
        {pages.length === 0 && (
          <div style={{ color: "#64748b", textAlign: "center", padding: 40 }}>
            No Confluence pages loaded. Trigger a sync first.
          </div>
        )}
      </div>
    </div>
  );
}
