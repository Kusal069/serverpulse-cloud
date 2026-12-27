/* ServerPulse Cloud — Browser REST Client */

const apiOutput = document.getElementById("apiOutput");
const lastApiCall = document.getElementById("lastApiCall");
const serversTableBody = document.getElementById("serversTableBody");
const incidentsTableBody = document.getElementById("incidentsTableBody");
const telemetryServerSelect = document.getElementById("telemetryServerSelect");
const slaReportBox = document.getElementById("slaReportBox");
const envFilter = document.getElementById("envFilter");

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function badgeClass(value) {
  return `badge badge-${String(value || "unknown").toLowerCase()}`;
}

async function apiRequest(method, path, body = null) {
  const options = {
    method,
    headers: { Accept: "application/json" },
  };
  if (body !== null) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  const response = await fetch(path, options);
  const text = await response.text();
  let parsed = null;
  try {
    parsed = text ? JSON.parse(text) : { status: "No Content" };
  } catch {
    parsed = { raw: text };
  }

  lastApiCall.textContent = `${method} ${path} -> HTTP ${response.status}`;
  apiOutput.textContent = JSON.stringify(parsed, null, 2);

  if (!response.ok) {
    throw new Error(parsed.detail || `Request failed with HTTP ${response.status}`);
  }
  return parsed;
}

async function loadHealth() {
  try {
    const data = await fetch("/api/v1/health").then((r) => r.json());
    const dbBadge = document.getElementById("dbBadge");
    const hostBadge = document.getElementById("hostBadge");
    dbBadge.textContent = data.database_connected
      ? `DB: ${data.database_engine} (${data.database_latency_ms} ms)`
      : `DB Disconnected: ${data.database_engine}`;
    dbBadge.classList.toggle("connected", Boolean(data.database_connected));
    hostBadge.textContent = `Host: ${window.location.host}`;
  } catch {
    document.getElementById("dbBadge").textContent = "Service unreachable";
  }
}

async function loadFleetSummary() {
  const s = await fetch("/api/v1/fleet/summary").then((r) => r.json());
  document.getElementById("kpiTotalServers").textContent = s.total_servers;
  document.getElementById(
    "kpiStatusSplit"
  ).textContent = `${s.healthy_servers} healthy · ${s.degraded_servers} degraded · ${s.critical_servers} critical`;
  document.getElementById("kpiHealthScore").textContent = s.average_health_score.toFixed(1);
  document.getElementById("kpiHeartbeats").textContent = `${s.total_heartbeats} telemetry heartbeats recorded`;
  document.getElementById("kpiOpenIncidents").textContent = s.open_incidents;
  document.getElementById("kpiResolvedIncidents").textContent = `${s.resolved_incidents} resolved historically`;
  document.getElementById("kpiSlaRate").textContent = `${s.sla_compliance_rate_pct}%`;
  document.getElementById("kpiSlaCount").textContent = `${s.sla_compliant_servers} servers fully compliant`;
}

async function loadServers() {
  const env = envFilter.value;
  const query = env ? `?environment=${encodeURIComponent(env)}` : "";
  const servers = await fetch(`/api/v1/servers${query}`).then((r) => r.json());

  const prevSelected = telemetryServerSelect.value;
  telemetryServerSelect.innerHTML = "";
  if (servers.length === 0) {
    telemetryServerSelect.innerHTML = `<option value="">No servers registered</option>`;
    serversTableBody.innerHTML = `<tr><td colspan="8" class="empty-cell">No servers registered yet. Click "Seed Demo Fleet" or register a server above.</td></tr>`;
    return;
  }

  for (const srv of servers) {
    const opt = document.createElement("option");
    opt.value = srv.id;
    opt.textContent = `#${srv.id} · ${srv.hostname} (${srv.region} · ${srv.status})`;
    telemetryServerSelect.appendChild(opt);
  }
  if (prevSelected && servers.some((s) => String(s.id) === String(prevSelected))) {
    telemetryServerSelect.value = prevSelected;
  }

  serversTableBody.innerHTML = servers
    .map(
      (srv) => `
      <tr>
        <td class="mono">#${srv.id}</td>
        <td><strong>${escapeHtml(srv.hostname)}</strong><br/><span class="empty-text mono">${escapeHtml(srv.ip_address)}</span></td>
        <td class="mono">${escapeHtml(srv.region)}</td>
        <td>${escapeHtml(srv.environment)}</td>
        <td>${srv.vcpu_count} vCPU · ${srv.memory_gb} GB · ${srv.disk_gb} GB</td>
        <td class="mono">${srv.sla_target_pct}%</td>
        <td><span class="${badgeClass(srv.status)}">${escapeHtml(srv.status)}</span></td>
        <td>
          <div class="action-group">
            <button type="button" class="btn btn-secondary btn-sm" onclick="inspectSla(${srv.id})">SLA Report</button>
            <button type="button" class="btn btn-danger btn-sm" onclick="removeServer(${srv.id})">Delete</button>
          </div>
        </td>
      </tr>`
    )
    .join("");
}

async function loadIncidents() {
  const incidents = await fetch("/api/v1/incidents").then((r) => r.json());
  if (incidents.length === 0) {
    incidentsTableBody.innerHTML = `<tr><td colspan="6" class="empty-cell">No incidents recorded.</td></tr>`;
    return;
  }

  incidentsTableBody.innerHTML = incidents
    .map(
      (inc) => `
      <tr>
        <td class="mono">#${inc.id}</td>
        <td class="mono">${escapeHtml(inc.server_hostname || `Server #${inc.server_id}`)}</td>
        <td><span class="${badgeClass(inc.severity)}">${escapeHtml(inc.severity)}</span></td>
        <td>${escapeHtml(inc.title)}${inc.resolution_note ? `<br/><span class="empty-text">Note: ${escapeHtml(inc.resolution_note)}</span>` : ""}</td>
        <td><span class="${badgeClass(inc.status)}">${escapeHtml(inc.status)}</span></td>
        <td>
          ${
            inc.status === "OPEN"
              ? `<button type="button" class="btn btn-secondary btn-sm" onclick="resolveIncident(${inc.id})">Resolve</button>`
              : `<span class="empty-text">Closed</span>`
          }
        </td>
      </tr>`
    )
    .join("");
}

async function refreshAll() {
  await Promise.all([loadHealth(), loadFleetSummary(), loadServers(), loadIncidents()]);
}

window.inspectSla = async function inspectSla(serverId) {
  try {
    const r = await apiRequest("GET", `/api/v1/servers/${serverId}/sla`);
    slaReportBox.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
        <div>
          <strong class="mono">${escapeHtml(r.hostname)}</strong>
          <div class="empty-text">Target SLA: ${r.sla_target_pct}% (Error Budget: ${r.monthly_error_budget_minutes} min/month)</div>
        </div>
        <span class="${badgeClass(r.sla_compliance_status)}">${escapeHtml(r.sla_compliance_status)}</span>
      </div>
      <div class="sla-metrics-grid">
        <div class="sla-tile"><span>Observed Availability</span><strong>${r.observed_availability_pct}%</strong></div>
        <div class="sla-tile"><span>Avg Health Score</span><strong>${r.avg_health_score} / 100</strong></div>
        <div class="sla-tile"><span>Heartbeats (H/D/C)</span><strong>${r.healthy_heartbeats} / ${r.degraded_heartbeats} / ${r.critical_heartbeats}</strong></div>
        <div class="sla-tile"><span>Avg CPU / Memory</span><strong>${r.avg_cpu_pct}% / ${r.avg_memory_pct}%</strong></div>
        <div class="sla-tile"><span>Avg / Peak Latency</span><strong>${r.avg_latency_ms} / ${r.peak_latency_ms} ms</strong></div>
        <div class="sla-tile"><span>Total / Open Incidents</span><strong>${r.total_incidents} / ${r.open_incidents}</strong></div>
      </div>
    `;
  } catch (err) {
    alert(err.message);
  }
};

window.removeServer = async function removeServer(serverId) {
  try {
    await apiRequest("DELETE", `/api/v1/servers/${serverId}`);
    await refreshAll();
  } catch (err) {
    alert(err.message);
  }
};

window.resolveIncident = async function resolveIncident(incidentId) {
  try {
    await apiRequest("PATCH", `/api/v1/incidents/${incidentId}/resolve`, {
      resolution_note: "Mitigated via operations dashboard and verified server recovery.",
    });
    await refreshAll();
  } catch (err) {
    alert(err.message);
  }
};

document.getElementById("registerForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = {
    hostname: fd.get("hostname"),
    ip_address: fd.get("ip_address"),
    region: fd.get("region"),
    os_name: fd.get("os_name"),
    environment: fd.get("environment"),
    vcpu_count: Number(fd.get("vcpu_count")),
    memory_gb: Number(fd.get("memory_gb")),
    disk_gb: Number(fd.get("disk_gb")),
    sla_target_pct: Number(fd.get("sla_target_pct")),
  };
  try {
    await apiRequest("POST", "/api/v1/servers", payload);
    e.target.reset();
    await refreshAll();
  } catch (err) {
    alert(err.message);
  }
});

document.getElementById("telemetryForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const serverId = fd.get("server_id");
  if (!serverId) {
    alert("Register or seed a server first.");
    return;
  }
  const payload = {
    cpu_pct: Number(fd.get("cpu_pct")),
    memory_pct: Number(fd.get("memory_pct")),
    disk_pct: Number(fd.get("disk_pct")),
    latency_ms: Number(fd.get("latency_ms")),
    http_status: Number(fd.get("http_status")),
    auto_resolve: fd.get("auto_resolve") === "on",
  };
  try {
    await apiRequest("POST", `/api/v1/servers/${serverId}/telemetry`, payload);
    await refreshAll();
    await window.inspectSla(serverId);
  } catch (err) {
    alert(err.message);
  }
});

document.querySelectorAll("[data-preset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const form = document.getElementById("telemetryForm");
    const preset = btn.dataset.preset;
    if (preset === "normal") {
      form.cpu_pct.value = "32.5";
      form.memory_pct.value = "49.0";
      form.disk_pct.value = "42.0";
      form.latency_ms.value = "95";
      form.http_status.value = "200";
    } else if (preset === "warning") {
      form.cpu_pct.value = "81.0";
      form.memory_pct.value = "74.5";
      form.disk_pct.value = "62.0";
      form.latency_ms.value = "720";
      form.http_status.value = "200";
    } else if (preset === "critical") {
      form.cpu_pct.value = "96.4";
      form.memory_pct.value = "94.1";
      form.disk_pct.value = "83.0";
      form.latency_ms.value = "2150";
      form.http_status.value = "503";
    }
  });
});

document.getElementById("seedBtn").addEventListener("click", async () => {
  try {
    await apiRequest("POST", "/api/v1/demo/seed");
    await refreshAll();
  } catch (err) {
    alert(err.message);
  }
});

document.getElementById("refreshBtn").addEventListener("click", refreshAll);
envFilter.addEventListener("change", loadServers);

refreshAll();
