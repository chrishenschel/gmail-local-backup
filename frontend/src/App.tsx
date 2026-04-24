import { useEffect, useRef, useState } from "react";

import MessageDetail from "./components/MessageDetail";
import MessageList from "./components/MessageList";
import SearchBar from "./components/SearchBar";

const apiUrl = import.meta.env.VITE_API_URL || "";
const PAGE_SIZE = 50;

const api = (path: string) => `${apiUrl}${path}`;

type MessageSummary = {
  gmail_id: string;
  primary_folder: string;
  subject: string;
  sender: string;
  date_iso: string;
  snippet: string;
  has_attachments: boolean;
};

type MessageDetailType = {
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
  attachments: Array<{
    id: number;
    filename: string;
    file_path: string;
    mime_type: string;
    size_bytes: number;
  }>;
};

type SyncStatusResponse = {
  is_running: boolean;
  last_error?: string | null;
  last_synced_at?: string | null;
  last_run_processed?: number;
  last_run_failed?: number;
  last_run_pages?: number;
  last_started_at?: string | null;
  last_finished_at?: string | null;
  stop_requested?: boolean;
};

type AuthStatus = {
  configured: boolean;
  authenticated: boolean;
};

export default function App() {
  const [q, setQ] = useState("");
  const [sender, setSender] = useState("");
  const [folder, setFolder] = useState("");
  const [folderOptions, setFolderOptions] = useState<string[]>([]);
  const [hasAttachment, setHasAttachment] = useState("");
  const [items, setItems] = useState<MessageSummary[]>([]);
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [showLogs, setShowLogs] = useState(true);
  const [detail, setDetail] = useState<MessageDetailType | null>(null);
  const [syncInfo, setSyncInfo] = useState<SyncStatusResponse>({
    is_running: false,
    last_error: null,
    last_synced_at: null,
    last_run_processed: 0,
    last_run_failed: 0,
    last_run_pages: 0,
    last_started_at: null,
    last_finished_at: null,
    stop_requested: false,
  });
  const [statusPollingHealthy, setStatusPollingHealthy] = useState(true);
  const [statusUpdatedAt, setStatusUpdatedAt] = useState<string | null>(null);
  const [syncLogLines, setSyncLogLines] = useState<string[]>([]);
  const [authStatus, setAuthStatus] = useState<AuthStatus>({ configured: false, authenticated: false });
  const [followLogs, setFollowLogs] = useState(true);
  const logsContainerRef = useRef<HTMLDivElement | null>(null);

  const fetchMessages = async (nextOffset: number) => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (sender) params.set("sender", sender);
    if (folder) params.set("folder", folder);
    if (hasAttachment) params.set("has_attachment", hasAttachment);
    params.set("limit", String(PAGE_SIZE));
    params.set("offset", String(nextOffset));
    const res = await fetch(api(`/api/messages?${params.toString()}`));
    if (!res.ok) return [];
    return (await res.json()) as MessageSummary[];
  };

  const resetSearch = async () => {
    const rows = await fetchMessages(0);
    setItems(rows);
    setOffset(rows.length);
    setHasMore(rows.length === PAGE_SIZE);
  };

  const loadMoreMessages = async () => {
    if (!hasMore || isLoadingMore) return;
    setIsLoadingMore(true);
    try {
      const rows = await fetchMessages(offset);
      setItems((prev) => [...prev, ...rows]);
      setOffset((prev) => prev + rows.length);
      setHasMore(rows.length === PAGE_SIZE);
    } finally {
      setIsLoadingMore(false);
    }
  };

  const refreshSyncStatus = async () => {
    try {
      const res = await fetch(api("/api/sync/status"));
      if (!res.ok) {
        throw new Error(`status fetch failed with ${res.status}`);
      }
      setSyncInfo(await res.json());
      setStatusPollingHealthy(true);
      setStatusUpdatedAt(new Date().toISOString());
    } catch {
      setStatusPollingHealthy(false);
    }
  };

  const refreshSyncLogs = async () => {
    const res = await fetch(api("/api/sync/logs?limit=200"));
    if (!res.ok) return;
    const payload = (await res.json()) as { lines: string[] };
    setSyncLogLines(payload.lines || []);
  };

  const refreshAuthStatus = async () => {
    const res = await fetch(api("/api/auth/status"));
    if (!res.ok) return;
    setAuthStatus(await res.json());
  };

  const loadFolders = async () => {
    const res = await fetch(api("/api/folders"));
    const rows = (await res.json()) as Array<{ folder: string; message_count: number }>;
    setFolderOptions(rows.map((row) => row.folder));
  };

  const runSync = async () => {
    const res = await fetch(api("/api/sync/run"), { method: "POST" });
    if (!res.ok) {
      return;
    }
    await refreshSyncStatus();
    await refreshSyncLogs();
    await resetSearch();
  };

  const stopSync = async () => {
    const res = await fetch(api("/api/sync/stop"), { method: "POST" });
    if (!res.ok) return;
    await refreshSyncStatus();
    await refreshSyncLogs();
  };

  const startAuth = async () => {
    const res = await fetch(api("/api/auth/start"));
    if (!res.ok) return;
    const payload = (await res.json()) as { authorization_url: string };
    if (payload.authorization_url) {
      window.location.href = payload.authorization_url;
    }
  };

  const selectMessage = async (id: string) => {
    const res = await fetch(api(`/api/messages/${id}`));
    setDetail(await res.json());
  };

  useEffect(() => {
    void resetSearch();
    void refreshSyncStatus();
    void refreshSyncLogs();
    void refreshAuthStatus();
    void loadFolders();
    const timer = setInterval(() => {
      void refreshSyncStatus();
      void refreshSyncLogs();
    }, 2000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const node = logsContainerRef.current;
    if (!node || !followLogs) return;
    node.scrollTop = node.scrollHeight;
  }, [syncLogLines, followLogs, showLogs]);

  const handleLogsScroll = () => {
    const node = logsContainerRef.current;
    if (!node) return;
    const nearBottom = node.scrollTop + node.clientHeight >= node.scrollHeight - 16;
    if (nearBottom) {
      setFollowLogs(true);
    } else if (followLogs) {
      setFollowLogs(false);
    }
  };

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("auth") === "success") {
      void refreshAuthStatus();
      params.delete("auth");
      const next = params.toString();
      window.history.replaceState({}, "", next ? `/?${next}` : "/");
    }
  }, []);

  return (
    <main
      style={{
        position: "fixed",
        inset: 0,
        padding: 20,
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        fontFamily: "Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
        background: "#f1f5f9",
        height: "100vh",
        overflow: "hidden",
        color: "#0f172a",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
        <h1 style={{ margin: 0 }}>Gmail Backup Search</h1>
        <div>
          <button
            onClick={runSync}
            disabled={syncInfo.is_running || !authStatus.authenticated}
            style={{
              padding: "10px 14px",
              borderRadius: 8,
              border: "none",
              background: syncInfo.is_running || !authStatus.authenticated ? "#94a3b8" : "#0f766e",
              color: "#fff",
              cursor: syncInfo.is_running || !authStatus.authenticated ? "not-allowed" : "pointer",
            }}
          >
            Run Sync
          </button>
          <button
            onClick={stopSync}
            disabled={!syncInfo.is_running}
            style={{
              marginLeft: 10,
              padding: "10px 14px",
              borderRadius: 8,
              border: "none",
              background: syncInfo.is_running ? "#b91c1c" : "#cbd5e1",
              color: "#fff",
              cursor: syncInfo.is_running ? "pointer" : "not-allowed",
            }}
          >
            Stop Sync
          </button>
          <button
            onClick={() => setShowLogs((value) => !value)}
            style={{
              marginLeft: 10,
              padding: "10px 14px",
              borderRadius: 8,
              border: "1px solid #94a3b8",
              background: "#fff",
              color: "#0f172a",
              cursor: "pointer",
            }}
          >
            {showLogs ? "Hide Logs" : "Show Logs"}
          </button>
          <span style={{ marginLeft: 10, color: "#334155" }}>
            Sync status: {!statusPollingHealthy ? "unknown" : syncInfo.is_running ? (syncInfo.stop_requested ? "stopping..." : "running") : "idle"}
          </span>
          {statusUpdatedAt ? (
            <span style={{ marginLeft: 10, color: "#64748b", fontSize: 12 }}>
              checked {new Date(statusUpdatedAt).toLocaleTimeString()}
            </span>
          ) : null}
          {syncInfo.last_error ? (
            <span style={{ marginLeft: 10, color: "#b91c1c" }}>Last error: {syncInfo.last_error}</span>
          ) : null}
        </div>
      </div>
      {!authStatus.authenticated ? (
        <div style={{ marginTop: 12, padding: 12, borderRadius: 10, border: "1px solid #fbbf24", background: "#fffbeb" }}>
          <strong>Authentication required.</strong>
          <div style={{ marginTop: 6, color: "#78350f" }}>
            {authStatus.configured
              ? "Connect your Gmail account to enable sync."
              : "Set OAuth env vars first: GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REDIRECT_URI."}
          </div>
          {authStatus.configured ? (
            <button
              onClick={startAuth}
              style={{
                marginTop: 8,
                padding: "8px 12px",
                borderRadius: 8,
                border: "none",
                background: "#1d4ed8",
                color: "#fff",
              }}
            >
              Connect Gmail
            </button>
          ) : null}
        </div>
      ) : null}
      <div style={{ marginTop: 12 }}>
        <SearchBar
          q={q}
          sender={sender}
          folder={folder}
          folderOptions={folderOptions}
          hasAttachment={hasAttachment}
          onChange={(next) => {
            setQ(next.q);
            setSender(next.sender);
            setFolder(next.folder);
            setHasAttachment(next.hasAttachment);
          }}
          onSearch={() => void resetSearch()}
        />
      </div>
      <div style={{ display: "flex", gap: 16, marginTop: 16, flex: 1, minHeight: 0 }}>
        <div style={{ width: 360, flexShrink: 0 }}>
          <MessageList
            items={items}
            onSelect={(id) => void selectMessage(id)}
            onLoadMore={() => void loadMoreMessages()}
            hasMore={hasMore}
            isLoadingMore={isLoadingMore}
            height="100%"
          />
        </div>
        <div
          style={{
            flex: 1,
            minWidth: 0,
            height: "100%",
            overflowY: "auto",
            border: "1px solid #e2e8f0",
            borderRadius: 10,
            background: "#fff",
            padding: 8,
          }}
        >
          <MessageDetail detail={detail} />
        </div>
        {showLogs ? (
          <div
            style={{
              width: 360,
              flexShrink: 0,
              border: "1px solid #e2e8f0",
              borderRadius: 10,
              background: "#0b1020",
              color: "#cbd5e1",
              height: "100%",
              display: "flex",
              flexDirection: "column",
            }}
          >
            <div style={{ padding: 10, borderBottom: "1px solid #334155", fontWeight: 600 }}>Sync Logs</div>
            <div
              ref={logsContainerRef}
              onScroll={handleLogsScroll}
              style={{
                flex: 1,
                overflow: "auto",
                fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
                fontSize: 12,
                padding: 10,
              }}
            >
              {syncLogLines.length === 0 ? (
                <div>No logs yet.</div>
              ) : (
                syncLogLines.map((line, idx) => <div key={idx}>{line}</div>)
              )}
            </div>
          </div>
        ) : null}
      </div>
    </main>
  );
}
