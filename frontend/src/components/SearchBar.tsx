type Props = {
  q: string;
  sender: string;
  folder: string;
  folderOptions: string[];
  hasAttachment: string;
  onChange: (next: { q: string; sender: string; folder: string; hasAttachment: string }) => void;
  onSearch: () => void;
};

export default function SearchBar({ q, sender, folder, folderOptions, hasAttachment, onChange, onSearch }: Props) {
  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "2fr 1fr 1fr 1fr auto",
        gap: 10,
        padding: 12,
        border: "1px solid #e2e8f0",
        borderRadius: 10,
        background: "#fff",
      }}
    >
      <input
        value={q}
        placeholder="Search subject, sender, body..."
        onChange={(e) => onChange({ q: e.target.value, sender, folder, hasAttachment })}
        style={{ padding: "10px 12px", borderRadius: 8, border: "1px solid #cbd5e1" }}
      />
      <input
        value={sender}
        placeholder="Sender filter"
        onChange={(e) => onChange({ q, sender: e.target.value, folder, hasAttachment })}
        style={{ padding: "10px 12px", borderRadius: 8, border: "1px solid #cbd5e1" }}
      />
      <select
        value={folder}
        onChange={(e) => onChange({ q, sender, folder: e.target.value, hasAttachment })}
        style={{ padding: "10px 12px", borderRadius: 8, border: "1px solid #cbd5e1" }}
      >
        <option value="">All folders</option>
        {folderOptions.map((value) => (
          <option key={value} value={value}>
            {value}
          </option>
        ))}
      </select>
      <select
        value={hasAttachment}
        onChange={(e) => onChange({ q, sender, folder, hasAttachment: e.target.value })}
        style={{ padding: "10px 12px", borderRadius: 8, border: "1px solid #cbd5e1" }}
      >
        <option value="">Any attachment state</option>
        <option value="true">Has attachments</option>
        <option value="false">No attachments</option>
      </select>
      <button
        onClick={onSearch}
        style={{ padding: "10px 14px", borderRadius: 8, border: "none", background: "#1d4ed8", color: "#fff" }}
      >
        Search
      </button>
    </div>
  );
}
