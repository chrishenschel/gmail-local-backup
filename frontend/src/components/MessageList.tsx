import type { UIEvent } from "react";

type MessageSummary = {
  gmail_id: string;
  primary_folder: string;
  subject: string;
  sender: string;
  date_iso: string;
  snippet: string;
  has_attachments: boolean;
};

type Props = {
  items: MessageSummary[];
  onSelect: (id: string) => void;
  onLoadMore: () => void;
  hasMore: boolean;
  isLoadingMore: boolean;
  height: string;
};

export default function MessageList({ items, onSelect, onLoadMore, hasMore, isLoadingMore, height }: Props) {
  const handleScroll = (event: UIEvent<HTMLDivElement>) => {
    const node = event.currentTarget;
    const nearBottom = node.scrollTop + node.clientHeight >= node.scrollHeight - 120;
    if (nearBottom && hasMore && !isLoadingMore) {
      onLoadMore();
    }
  };

  return (
    <div
      onScroll={handleScroll}
      style={{
        border: "1px solid #e2e8f0",
        borderRadius: 10,
        overflowY: "auto",
        overflowX: "hidden",
        background: "#fff",
        height,
      }}
    >
      {items.map((m) => (
        <div
          key={m.gmail_id}
          onClick={() => onSelect(m.gmail_id)}
          style={{ borderBottom: "1px solid #e2e8f0", padding: 12, cursor: "pointer", minWidth: 0 }}
        >
          <strong
            style={{
              fontSize: 15,
              display: "inline-block",
              maxWidth: "100%",
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
              verticalAlign: "bottom",
            }}
          >
            {m.subject || "(no subject)"}
          </strong>
          <span
            style={{
              marginLeft: 8,
              fontSize: 12,
              padding: "2px 8px",
              borderRadius: 999,
              background: "#dbeafe",
              color: "#1e3a8a",
              verticalAlign: "middle",
            }}
          >
            {m.primary_folder}
          </span>
          <div
            style={{
              color: "#334155",
              marginTop: 2,
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
            title={m.sender}
          >
            {m.sender}
          </div>
          <div style={{ color: "#64748b", fontSize: 13 }}>{new Date(m.date_iso).toLocaleString()}</div>
          <div
            style={{
              marginTop: 6,
              color: "#0f172a",
              overflow: "hidden",
              textOverflow: "ellipsis",
              display: "-webkit-box",
              WebkitLineClamp: 2,
              WebkitBoxOrient: "vertical",
              wordBreak: "break-word",
            }}
          >
            {m.snippet}
          </div>
          <div style={{ marginTop: 6, color: "#475569", fontSize: 13 }}>
            {m.has_attachments ? "📎 Has attachments" : "No attachments"}
          </div>
        </div>
      ))}
      {items.length === 0 ? <div style={{ padding: 12, color: "#64748b" }}>No messages found.</div> : null}
      {isLoadingMore ? <div style={{ padding: 12, color: "#334155" }}>Loading more...</div> : null}
      {!hasMore && items.length > 0 ? <div style={{ padding: 12, color: "#64748b" }}>End of list.</div> : null}
    </div>
  );
}
