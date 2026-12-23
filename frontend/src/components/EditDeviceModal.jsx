import { useState } from "react";
import Modal from "./Modal";

const TYPES = ["access_point", "switch", "router", "gateway"];

export default function EditDeviceModal({ device, onSave, onClose }) {
  const [form, setForm] = useState({
    name: device.name,
    mac_address: device.mac_address,
    ssid: device.ssid,
    vlan_id: device.vlan_id,
    location: device.location,
    device_type: device.device_type,
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onSave(device.id, { ...form, vlan_id: Number(form.vlan_id) });
      onClose();
    } catch (err) {
      setError(err.details?.length ? err.details.map((d) => `${d.field}: ${d.message}`).join("; ") : err.message);
      setBusy(false);
    }
  };

  return (
    <Modal title={`Edit ${device.name}`} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <label>Management IP <span className="muted small">(fixed after onboarding)</span>
          <input value={device.ip_address} disabled />
        </label>
        <label>Name<input value={form.name} onChange={set("name")} required maxLength={64} /></label>
        <label>MAC address<input value={form.mac_address} onChange={set("mac_address")} required /></label>
        <label>SSID<input value={form.ssid} onChange={set("ssid")} required maxLength={32} /></label>
        <label>VLAN ID<input type="number" min="1" max="4094" value={form.vlan_id} onChange={set("vlan_id")} required /></label>
        <label>Location<input value={form.location} onChange={set("location")} maxLength={128} /></label>
        <label>Device type
          <select value={form.device_type} onChange={set("device_type")}>
            {[...new Set([...TYPES, form.device_type])].map((t) => <option key={t} value={t}>{t.replace(/_/g, " ")}</option>)}
          </select>
        </label>
        {error && <div className="inline-error">{error}</div>}
        <div className="row end">
          <button type="button" className="ghost" onClick={onClose}>Cancel</button>
          <button disabled={busy}>{busy ? "Saving…" : "Save & push"}</button>
        </div>
      </form>
    </Modal>
  );
}
