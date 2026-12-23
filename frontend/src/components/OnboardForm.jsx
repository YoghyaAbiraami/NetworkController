import { useState } from "react";

export default function OnboardForm({ onOnboard }) {
  const [ip, setIp] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onOnboard(ip.trim());
      setIp("");
    } catch (err) {
      const detail = err.details?.map((d) => `${d.field}: ${d.message}`).join("; ");
      setError(detail || err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel">
      <h2>Onboard device</h2>
      <form className="row" onSubmit={submit}>
        <input placeholder="Device IP, e.g. 172.28.0.21" value={ip} onChange={(e) => setIp(e.target.value)} required />
        <button disabled={busy}>{busy ? "Connecting…" : "Onboard"}</button>
      </form>
      {error && <div className="inline-error">{error}</div>}
    </section>
  );
}
