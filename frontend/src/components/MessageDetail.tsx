import { useMemo, useState } from "react";

type Attachment = {
  id: number;
  filename: string;
  file_path: string;
  mime_type: string;
  size_bytes: number;
};

type Detail = {
  gmail_id: string;
  primary_folder: string;
  label_ids: string;
  subject: string;
  sender: string;
  recipients: string;
  date_iso: string;
  body_text: string;
  body_html: string;
  eml_path: string;
  attachments: Attachment[];
};

type Props = {
  detail: Detail | null;
};

export default function MessageDetail({ detail }: Props) {
  const [mode, setMode] = useState<"html" | "text">("html");

  const htmlDoc = useMemo(() => {
    if (!detail?.body_html) return "";
    // Render email HTML in a sandboxed iframe with explicit UTF-8 charset.
    return `<!doctype html><html><head><meta charset="utf-8" /></head><body>${detail.body_html}</body></html>`;
  }, [detail]);

  if (!detail) return <div style={{ color: "#64748b" }}>Select a message to view details.</div>;
  return (
    <div style={{ padding: 12, border: "1px solid #e2e8f0", borderRadius: 10, background: "#fff" }}>
      <h2 style={{ marginTop: 0 }}>{detail.subject || "(no subject)"}</h2>
      <div style={{ color: "#334155", lineHeight: 1.5 }}>
        <div>
          <strong>From:</strong> {detail.sender}
        </div>
        <div>
          <strong>To:</strong> {detail.recipients}
        </div>
        <div>
          <strong>Folder:</strong> {detail.primary_folder}
        </div>
        <div>
          <strong>Labels:</strong> {detail.label_ids || "-"}
        </div>
        <div>
          <strong>Date:</strong> {new Date(detail.date_iso).toLocaleString()}
        </div>
        <div>
          <strong>EML:</strong> <code>{detail.eml_path}</code>
        </div>
      </div>
      <h3>Body</h3>
      <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
        <button
          onClick={() => setMode("html")}
          style={{ background: mode === "html" ? "#1d4ed8" : "#e2e8f0", color: mode === "html" ? "#fff" : "#0f172a" }}
        >
          HTML
        </button>
        <button
          onClick={() => setMode("text")}
          style={{ background: mode === "text" ? "#1d4ed8" : "#e2e8f0", color: mode === "text" ? "#fff" : "#0f172a" }}
        >
          Text
        </button>
      </div>
      {mode === "html" && detail.body_html ? (
        <iframe
          title={`html-email-${detail.gmail_id}`}
          srcDoc={htmlDoc}
          sandbox=""
          style={{ width: "100%", minHeight: 420, border: "1px solid #cbd5e1", borderRadius: 8, background: "#fff" }}
        />
      ) : (
        <pre
          style={{
            whiteSpace: "pre-wrap",
            wordBreak: "break-word",
            padding: 12,
            background: "#f8fafc",
            border: "1px solid #cbd5e1",
            borderRadius: 8,
            maxHeight: 420,
            overflow: "auto",
          }}
        >
          {detail.body_text || "(no plain text body)"}
        </pre>
      )}
      <h3>Attachments</h3>
      <ul style={{ paddingLeft: 18 }}>
        {detail.attachments.map((a) => (
          <li key={a.id} style={{ marginBottom: 6 }}>
            <a href={`/api/files/attachment/${a.id}`} target="_blank" rel="noreferrer" style={{ fontWeight: 600 }}>
              {a.filename}
            </a>{" "}
            ({a.mime_type}, {a.size_bytes} bytes)
            <div style={{ color: "#475569" }}>
              <code>{a.file_path}</code>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
