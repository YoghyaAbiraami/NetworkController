const fmt = (ts) => (ts ? new Date(ts).toLocaleString() : "—");

export function Badge({ value }) {
  const tone = { online: "good", synced: "good", offline: "bad", device_unreachable: "bad", out_of_sync: "warn" }[value] || "";
  return <span className={`badge ${tone}`}>{value.replace(/_/g, " ")}</span>;
}

export default function DeviceTable({ devices, onEdit, onDelete, onDetails }) {
  return (
    <section className="panel">
      <h2>Devices</h2>
      {devices.length === 0 ? (
        <p className="muted">No devices onboarded yet. Enter a device IP above (e.g. 172.28.0.21).</p>
      ) : (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Name</th><th>IP</th><th>MAC</th><th>SSID</th><th>VLAN</th><th>Location</th>
                <th>Type</th><th>Health</th><th>Config sync</th><th>Last seen</th><th />
              </tr>
            </thead>
            <tbody>
              {devices.map((d) => (
                <tr key={d.id}>
                  <td><strong>{d.name}</strong><div className="muted small">{d.device_id}</div></td>
                  <td>{d.ip_address}</td>
                  <td className="mono">{d.mac_address}</td>
                  <td>{d.ssid}</td>
                  <td>{d.vlan_id}</td>
                  <td>{d.location || "—"}</td>
                  <td>{d.device_type.replace(/_/g, " ")}</td>
                  <td><Badge value={d.status} /></td>
                  <td><Badge value={d.sync_status} /><div className="muted small">v{d.applied_version}</div></td>
                  <td className="small">{fmt(d.last_seen)}</td>
                  <td className="actions">
                    <button className="ghost" onClick={() => onDetails(d)}>Details</button>
                    <button className="ghost" onClick={() => onEdit(d)}>Edit</button>
                    <button className="ghost danger" onClick={() => onDelete(d)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
