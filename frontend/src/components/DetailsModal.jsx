import { useEffect, useState } from "react";
import { api } from "../api";
import Modal from "./Modal";
import { Badge } from "./DeviceTable";

const FIELDS = ["name", "mac_address", "ssid", "vlan_id", "location", "device_type"];

export default function DetailsModal({ device, onClose }) {
  const [config, setConfig] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([api.config(device.id), api.history(device.id)])
      .then(([c, h]) => { setConfig(c); setHistory(h); })
      .catch((e) => setError(e.message));
  }, [device.id]);

  return (
    <Modal title={`${device.name} — details`} onClose={onClose}>
      {error && <div className="inline-error">{error}</div>}
      {config && (
        <>
          <h3>Configuration</h3>
          <p className="muted small">
            Sync: <Badge value={config.sync_status} /> · applied version v{config.applied_version}
            {config.last_sync_error && <> · last error: {config.last_sync_error}</>}
          </p>
          <table>
            <thead><tr><th>Field</th><th>Controller (desired)</th><th>Device (live)</th></tr></thead>
            <tbody>
              {FIELDS.map((f) => {
                const live = config.live?.config?.[f];
                const differs = config.live && String(live) !== String(config.desired[f]);
                return (
                  <tr key={f} className={differs ? "diff" : ""}>
                    <td>{f}</td><td>{String(config.desired[f])}</td>
                    <td>{config.live ? String(live) : <span className="muted">n/a</span>}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {config.live && <p className="muted small">Live device version: v{config.live.config_version}</p>}
          {config.live_error && <p className="muted small">Live copy unavailable: {config.live_error}</p>}
        </>
      )}
      <h3>Status history</h3>
      {history.length === 0 ? <p className="muted">No changes recorded.</p> : (
        <table>
          <thead><tr><th>Time</th><th>Status</th><th>Reason</th></tr></thead>
          <tbody>
            {history.map((h) => (
              <tr key={h.id}>
                <td className="small">{new Date(h.timestamp).toLocaleString()}</td>
                <td><Badge value={h.status} /></td>
                <td className="small">{h.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </Modal>
  );
}
