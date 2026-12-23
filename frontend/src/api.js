// All communication with the controller goes through these REST calls.
async function request(path, options = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (res.status === 204) return null;
  let body = null;
  try {
    body = await res.json();
  } catch {
    /* non-JSON error */
  }
  if (!res.ok) {
    const err = new Error(body?.error?.message || `Request failed (${res.status})`);
    err.status = res.status;
    err.details = body?.error?.details || [];
    throw err;
  }
  return body;
}

export const api = {
  listDevices: () => request("/devices"),
  summary: () => request("/summary"),
  onboard: (ip_address, port) =>
    request("/devices", { method: "POST", body: JSON.stringify({ ip_address, ...(port ? { port: Number(port) } : {}) }) }),
  update: (id, data) => request(`/devices/${id}/config`, { method: "PUT", body: JSON.stringify(data) }),
  remove: (id) => request(`/devices/${id}`, { method: "DELETE" }),
  config: (id) => request(`/devices/${id}/config`),
  history: (id) => request(`/devices/${id}/history`),
};
