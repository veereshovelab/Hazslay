const map = L.map("map", { zoomControl: true }).setView([12.927, 77.519], 12);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "© OpenStreetMap contributors",
}).addTo(map);

const facilityLayer = L.layerGroup().addTo(map);
const hazardLayer = L.layerGroup().addTo(map);
const routeLayer = L.layerGroup().addTo(map);
const truckMarkers = new Map();
let lastState = null;
let socket = null;
let reconnectTimer = null;

const byId = (id) => document.getElementById(id);
const label = (value) => String(value ?? "Not set");
const hours = (value) => value == null ? "Not set" : `${Number(value).toFixed(1)} h`;
const token = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const colors = { depot: token("--color-accent"), camp: token("--color-muted"), safe: token("--color-safe"), baseline: token("--color-route-muted"), hazard: token("--color-danger"), truck: token("--color-focus"), warning: token("--color-warning") };

function showError(message) { byId("error-message").textContent = message || ""; }

async function refresh() {
  try {
    const response = await fetch("/api/state");
    if (!response.ok) throw new Error(`State request failed (${response.status})`);
    render(await response.json());
    showError("");
  } catch (error) {
    showError(error.message);
  }
}

function render(state) {
  lastState = state;
  const weather = state.weather || {};
  const threat = state.threat || {};
  byId("clock").textContent = state.sim?.clock_utc ? new Date(state.sim.clock_utc).toLocaleTimeString() : "Not set";
  byId("sim-clock").textContent = state.sim?.clock_utc ? new Date(state.sim.clock_utc).toLocaleString() : "Not set";
  byId("threat-level").textContent = label(threat.level);
  byId("threat-level").className = `level ${String(threat.level || "normal").toLowerCase()}`;
  byId("threat-trend").textContent = `${label(weather.trend)}; ${label(weather.rain_accumulation_mm?.["24h"])} mm forecast in 24 hours`;
  byId("onset").textContent = hours(weather.hours_to_onset);
  byId("peak").textContent = hours(weather.hours_to_peak);
  byId("clear").textContent = hours(weather.hours_to_clear);
  byId("confidence").textContent = `Confidence ${Math.round(Number(weather.confidence || 0) * 100)}%`;
  byId("agent-source").textContent = threat.level ? "Rules and replay" : "Scenario";
  byId("agent-note").textContent = threat.reasoning || "Weather Sentinel uses deterministic rules and replay. Quantities and routes remain code-owned.";
  drawForecast(weather.rain_accumulation_mm || {});
  drawFacilities(state.facilities || []);
  drawHazards(state.hazards || []);
  drawRoutes(state.routes || {});
  drawAllocations(state.allocations || []);
  drawEvaluation(state.evaluation || {});
  updateTrucks(state.vehicles || []);
  byId("play").textContent = state.sim?.running ? "Pause" : "Play";
  byId("route-note").textContent = state.routes?.source || "Routes use cached OSRM alternatives when available.";
}

function drawForecast(accumulation) {
  const values = ["1h", "3h", "6h", "12h", "24h", "48h"].map((key) => Number(accumulation[key] || 0));
  const peak = Math.max(1, ...values);
  byId("forecast").innerHTML = values.map((value, i) => `<span title="${[1,3,6,12,24,48][i]} hour accumulation: ${value} mm" style="height:${Math.max(4, Math.round((value / peak) * 64))}px"></span>`).join("");
}

function drawFacilities(facilities) {
  facilityLayer.clearLayers();
  for (const facility of facilities) {
    const color = facility.kind === "relief_depot" ? colors.depot : colors.camp;
    L.circleMarker([facility.lat, facility.lon], { radius: facility.kind === "relief_depot" ? 8 : 6, color, fillColor: color, fillOpacity: 0.9, weight: 2 })
      .bindPopup(`<strong>${facility.name}</strong><br>${facility.kind.replaceAll("_", " ")}<br>Synthetic demo location`)
      .addTo(facilityLayer);
  }
}

function drawHazards(hazards) {
  hazardLayer.clearLayers();
  for (const hazard of hazards) {
    const color = Number(hazard.severity) >= 4 ? colors.hazard : colors.warning;
    L.circle([hazard.lat, hazard.lon], { radius: hazard.radius_m || 180, color, fillColor: color, fillOpacity: 0.14, weight: 1.5 })
    .bindPopup(`<strong>${hazard.name}</strong><br>Severity ${hazard.severity}. Depth heuristic ${hazard.expected_depth_cm ?? "Not set"} cm`)
      .addTo(hazardLayer);
  }
}

function drawRoutes(routes) {
  routeLayer.clearLayers();
  if (routes.naive) L.polyline(routes.naive, { color: colors.baseline, weight: 4, opacity: 0.9 }).bindTooltip("Naive route, schematic").addTo(routeLayer);
  if (routes.safe) L.polyline(routes.safe, { color: colors.safe, weight: 5, opacity: 0.95 }).bindTooltip("Safe route, schematic").addTo(routeLayer);
}

function drawAllocations(rows) {
  byId("allocations").innerHTML = rows.map((row) => {
    const reason = row.rationale || (row.reason_codes || []).join(", ");
    const source = row.source_facility_id ? row.source_facility_id.slice(-4) : "Not set";
    return `<tr><td>${row.item_code} at camp ${row.facility_id.slice(-4)}</td><td class="decision">${row.decision}</td><td>${source}</td><td>${Number(row.qty || 0).toLocaleString()}</td><td>${hours(row.eta_h)}</td><td class="reason">${reason}</td></tr>`;
  }).join("") || `<tr><td colspan="6">No allocation decisions yet.</td></tr>`;
}

function drawEvaluation(evaluation) {
  const entries = [
    ["Demand met", evaluation.demand_met_pct, (value) => `${Number(value || 0).toFixed(1)}%`],
    ["Kilometres in hazard zones", evaluation.km_in_hazard_zones, (value) => `${Number(value || 0).toFixed(2)} km`],
    ["Time to first dispatch", evaluation.time_to_first_dispatch_min, (value) => `${Number(value || 0).toFixed(1)} min`],
  ];
  byId("eval-basis").textContent = evaluation.basis || "Calculated from the synthetic demo";
  byId("evaluation").innerHTML = entries.map(([title, values, format]) => `<div class="evaluation-metric"><h3>${title}</h3><div class="evaluation-values"><span>Smart<strong>${format(values?.smart)}</strong></span><span>Baseline<strong>${format(values?.baseline)}</strong></span></div></div>`).join("");
}

function updateTrucks(vehicles) {
  for (const vehicle of vehicles) {
    const position = [vehicle.lat, vehicle.lon];
    let marker = truckMarkers.get(vehicle.id);
    if (!marker) {
      marker = L.circleMarker(position, { radius: 7, color: colors.truck, fillColor: colors.truck, fillOpacity: 1, weight: 2 });
      marker.bindPopup(`${vehicle.plate}<br>${vehicle.status}`);
      marker.addTo(map);
      truckMarkers.set(vehicle.id, marker);
    } else {
      marker.setLatLng(position);
      marker.setPopupContent(`${vehicle.plate}<br>${vehicle.status}`);
    }
  }
}

async function post(path, body = {}) {
  try {
    const response = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (!response.ok) throw new Error(`Control request failed (${response.status})`);
    render(await response.json());
    showError("");
  } catch (error) { showError(error.message); }
}

byId("play").addEventListener("click", () => post(lastState?.sim?.running ? "/api/sim/pause" : "/api/sim/start"));
byId("advance").addEventListener("click", () => post("/api/sim/advance", { hours: 1 }));
byId("inject").addEventListener("click", () => post("/api/inject/hazard", { name: "Demo injected junction closure", lat: 12.929, lon: 77.515, severity: 5, radius_m: 220 }));
byId("reset").addEventListener("click", () => post("/api/sim/reset"));

function connect() {
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  socket = new WebSocket(`${protocol}://${location.host}/ws/stream`);
  socket.onopen = () => { byId("connection-label").textContent = "Live stream"; };
  socket.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (message.type === "telemetry") updateTrucks(message.vehicles || []);
  };
  socket.onclose = () => {
    byId("connection-label").textContent = "Reconnecting";
    refresh();
    clearTimeout(reconnectTimer);
    reconnectTimer = setTimeout(connect, 2000);
  };
  socket.onerror = () => socket.close();
}

refresh();
connect();
