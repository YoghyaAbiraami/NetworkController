export default function SummaryBar({ summary }) {
  if (!summary) return null;
  const cards = [
    ["Devices", summary.total, ""],
    ["Online", summary.online, "good"],
    ["Offline", summary.offline, summary.offline ? "bad" : ""],
    ["Synced", summary.synced, "good"],
    ["Out of sync", summary.out_of_sync, summary.out_of_sync ? "warn" : ""],
    ["Unreachable", summary.device_unreachable, summary.device_unreachable ? "bad" : ""],
  ];
  return (
    <section className="cards">
      {cards.map(([label, value, tone]) => (
        <div key={label} className={`card ${tone}`}>
          <div className="card-value">{value}</div>
          <div className="card-label">{label}</div>
        </div>
      ))}
    </section>
  );
}
