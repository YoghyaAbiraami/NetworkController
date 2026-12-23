import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import SummaryBar from "./components/SummaryBar";
import OnboardForm from "./components/OnboardForm";
import DeviceTable from "./components/DeviceTable";
import EditDeviceModal from "./components/EditDeviceModal";
import DetailsModal from "./components/DetailsModal";

export default function App() {
  const [devices, setDevices] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [editing, setEditing] = useState(null);
  const [details, setDetails] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const [d, s] = await Promise.all([api.listDevices(), api.summary()]);
      setDevices(d);
      setSummary(s);
      setLoadError(null);
    } catch (e) {
      setLoadError(e.message);
    }
  }, []);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 5000);
    return () => clearInterval(timer);
  }, [refresh]);

  useEffect(() => {
    if (!notice) return;
    const t = setTimeout(() => setNotice(null), 6000);
    return () => clearTimeout(t);
  }, [notice]);

  const onboard = async (ip, port) => {
    const device = await api.onboard(ip, port);
    setNotice({ type: "ok", text: `Onboarded ${device.name} (${device.device_id})` });
    refresh();
  };

  const save = async (id, data) => {
    const device = await api.update(id, data);
    if (device.sync_status === "synced") {
      setNotice({ type: "ok", text: `${device.name}: configuration delivered (v${device.applied_version})` });
    } else {
      setNotice({ type: "warn", text: `${device.name}: saved, but the device is ${device.sync_status.replace(/_/g, " ")}. It will be re-synced automatically.` });
    }
    refresh();
  };

  const remove = async (device) => {
    if (!window.confirm(`Remove ${device.name} (${device.ip_address}) from the controller?`)) return;
    try {
      await api.remove(device.id);
      setNotice({ type: "ok", text: `Removed ${device.name}` });
      refresh();
    } catch (e) {
      setNotice({ type: "error", text: e.message });
    }
  };

  return (
    <div className="page">
      <header>
        <h1>Network Controller</h1>
        <span className="muted">Auto-refreshes every 5s</span>
      </header>

      {loadError && <div className="banner error">Cannot reach controller API: {loadError}</div>}
      {notice && <div className={`banner ${notice.type}`}>{notice.text}</div>}

      <SummaryBar summary={summary} />
      <OnboardForm onOnboard={onboard} />
      <DeviceTable devices={devices} onEdit={setEditing} onDelete={remove} onDetails={setDetails} />

      {editing && <EditDeviceModal device={editing} onSave={save} onClose={() => setEditing(null)} />}
      {details && <DetailsModal device={details} onClose={() => setDetails(null)} />}
    </div>
  );
}
