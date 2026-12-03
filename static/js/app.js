/* CourierIQ Full-Stack Frontend Application */
(() => {
  const state = {
    data: null,
    benchmarks: null,
    docs: null,
    activePage: "dashboard",
    capTimer: null,
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function toast(msg, isError = false) {
    const box = $("#toast-container");
    const el = document.createElement("div");
    el.className = `toast ${isError ? "error" : ""}`;
    el.textContent = msg;
    box.appendChild(el);
    setTimeout(() => el.remove(), 3800);
  }

  async function api(url, options = {}) {
    const res = await fetch(url, options);
    const contentType = res.headers.get("content-type") || "";
    if (!res.ok) {
      let detail = `Request failed (${res.status})`;
      if (contentType.includes("application/json")) {
        const err = await res.json();
        detail = err.detail || detail;
      }
      throw new Error(detail);
    }
    return contentType.includes("application/json") ? res.json() : res;
  }

  function kpiHtml(cards) {
    return cards
      .map(
        (c) => `
      <div class="kpi-card">
        <div class="kpi-label">${esc(c.label)}</div>
        <div class="kpi-value">${esc(c.value)}</div>
        <div class="kpi-sub">${esc(c.sub || "")}</div>
      </div>`
      )
      .join("");
  }

  function renderTable(tableEl, columns, rows) {
    if (!tableEl) return;
    const thead = `<thead><tr>${columns.map((c) => `<th>${esc(c.label)}</th>`).join("")}</tr></thead>`;
    const tbody = `<tbody>${rows
      .map(
        (r) =>
          `<tr>${columns
            .map((c) => `<td>${c.raw ? c.render(r) : esc(c.render ? c.render(r) : r[c.key])}</td>`)
            .join("")}</tr>`
      )
      .join("")}</tbody>`;
    tableEl.innerHTML = thead + tbody;
  }

  function statusBadge(status) {
    const cls = status === "Selected" ? "badge-selected" : status === "Rejected" ? "badge-rejected" : "";
    return `<span class="badge ${cls}">${esc(status)}</span>`;
  }

  // ---------------- Navigation & Tabs ----------------
  function navigateTo(page) {
    state.activePage = page;
    $$(".nav-item").forEach((a) => a.classList.toggle("active", a.dataset.page === page));
    $$(".page").forEach((s) => s.classList.toggle("active", s.id === `page-${page}`));
    $("#sidebar").classList.remove("open");

    if (page === "performance" && !state.benchmarks) loadBenchmarks();
    if (page === "docs" && !state.docs) loadDocs();

    setTimeout(() => {
      $$(".js-plotly-plot").forEach((plot) => Plotly.Plots.resize(plot));
    }, 60);
  }

  function setupTabs() {
    $$(".tab-bar").forEach((bar) => {
      bar.addEventListener("click", (e) => {
        const btn = e.target.closest(".tab-btn");
        if (!btn) return;
        const container = bar.parentElement;
        bar.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        container.querySelectorAll(".tab-panel").forEach((p) => {
          p.classList.toggle("active", p.id === btn.dataset.tab);
        });
        setTimeout(() => {
          container.querySelectorAll(".js-plotly-plot").forEach((plot) => Plotly.Plots.resize(plot));
        }, 50);
      });
    });
  }

  // ---------------- Controls Sync ----------------
  function syncSidebarControls() {
    const { settings, locations } = state.data;
    $("#ctrl-vehicle-id").value = settings.vehicle_id;
    $("#ctrl-capacity").value = settings.max_capacity;
    $("#ctrl-cap-val").textContent = Number(settings.max_capacity).toFixed(1);
    $("#knap-cap-slider").value = settings.max_capacity;
    $("#knap-cap-label").textContent = `${Number(settings.max_capacity).toFixed(1)} kg`;

    const depotSel = $("#ctrl-depot");
    depotSel.innerHTML = locations
      .map((l) => `<option value="${esc(l.location_name)}">${esc(l.location_name)}</option>`)
      .join("");
    depotSel.value = settings.starting_depot;
    $("#ctrl-objective").value = settings.knapsack_objective;
    $("#ctrl-graph-mode").value = settings.graph_mode;
    $("#ctrl-return-depot").checked = Boolean(settings.return_to_depot);

    const p = state.data.plan;
    $("#live-status-pill").textContent = `${p.vehicle.current_load.toFixed(1)} / ${p.vehicle.max_capacity.toFixed(1)} kg • Tour ${p.tsp.total_distance.toFixed(1)}`;
  }

  async function pushSettings(overrides = {}) {
    const payload = {
      vehicle_id: $("#ctrl-vehicle-id").value.trim() || "CIQ-VAN-01",
      max_capacity: parseFloat($("#ctrl-capacity").value),
      starting_depot: $("#ctrl-depot").value,
      knapsack_objective: $("#ctrl-objective").value,
      graph_mode: $("#ctrl-graph-mode").value,
      knn_k: 4,
      return_to_depot: $("#ctrl-return-depot").checked,
      ...overrides,
    };
    try {
      state.data = await api("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      renderAll();
    } catch (err) {
      toast(err.message, true);
    }
  }

  // ---------------- Plotly Builders ----------------
  const plotlyDarkLayout = {
    paper_bgcolor: "#0b1222",
    plot_bgcolor: "#0f172a",
    font: { color: "#cbd5e1", family: "Inter, sans-serif" },
    xaxis: { title: "X Coordinate (Sample Units)", gridcolor: "#1e293b", zerolinecolor: "#334155" },
    yaxis: { title: "Y Coordinate (Sample Units)", gridcolor: "#1e293b", zerolinecolor: "#334155" },
    legend: { orientation: "h", y: 1.08, x: 0 },
    margin: { l: 48, r: 20, t: 45, b: 45 },
  };

  function renderGraphPlot(divId, highlightTarget = null) {
    const { locations, plan } = state.data;
    const locMap = Object.fromEntries(locations.map((l) => [l.location_name, l]));
    const traces = [];

    const edgeX = [], edgeY = [], midX = [], midY = [], midTxt = [];
    for (const e of plan.graph.edges) {
      const a = locMap[e.from], b = locMap[e.to];
      if (!a || !b) continue;
      edgeX.push(a.x, b.x, null);
      edgeY.push(a.y, b.y, null);
      midX.push((a.x + b.x) / 2);
      midY.push((a.y + b.y) / 2);
      midTxt.push(`${e.from} ↔ ${e.to}: ${e.weight.toFixed(2)}`);
    }

    traces.push({
      x: edgeX, y: edgeY, mode: "lines",
      line: { width: 1.2, color: "rgba(100,149,237,0.34)" },
      hoverinfo: "none", name: "Edges",
    });
    traces.push({
      x: midX, y: midY, mode: "markers",
      marker: { size: 6, color: "rgba(34,211,238,0.28)" },
      text: midTxt, hovertemplate: "%{text}<extra></extra>", name: "Edge Weights",
    });

    if (highlightTarget && plan.dijkstra.paths[highlightTarget]) {
      const path = plan.dijkstra.paths[highlightTarget];
      if (path.length >= 2) {
        traces.push({
          x: path.map((n) => locMap[n].x),
          y: path.map((n) => locMap[n].y),
          mode: "lines+markers",
          line: { width: 4, color: "#22d3ee" },
          marker: { size: 10, color: "#22d3ee" },
          text: path.map((n, i) => `${n} (Hop ${i})`),
          hovertemplate: "%{text}<extra></extra>",
          name: `Shortest Path -> ${highlightTarget}`,
        });
      }
    }

    const depotName = plan.vehicle.starting_depot;
    const others = locations.filter((l) => l.location_name !== depotName);
    const depot = locations.find((l) => l.location_name === depotName);

    traces.push({
      x: others.map((l) => l.x), y: others.map((l) => l.y),
      mode: "markers+text", text: others.map((l) => l.location_name),
      textposition: "top center", textfont: { color: "#e2e8f0", size: 11 },
      marker: { size: 13, color: "#3b82f6", line: { width: 2, color: "#93c5fd" } },
      name: "Delivery Points",
    });

    if (depot) {
      traces.push({
        x: [depot.x], y: [depot.y], mode: "markers+text",
        text: [`★ ${depot.location_name}`], textposition: "top center",
        textfont: { color: "#22d3ee", size: 12 },
        marker: { size: 19, symbol: "diamond", color: "#06b6d4", line: { width: 2, color: "#fff" } },
        name: "Depot",
      });
    }

    Plotly.newPlot(divId, traces, { ...plotlyDarkLayout }, { responsive: true });
  }

  function renderRoutePlot(divId) {
    const { locations, plan } = state.data;
    const locMap = Object.fromEntries(locations.map((l) => [l.location_name, l]));
    const traces = [];

    const edgeX = [], edgeY = [];
    for (const e of plan.graph.edges) {
      const a = locMap[e.from], b = locMap[e.to];
      if (!a || !b) continue;
      edgeX.push(a.x, b.x, null);
      edgeY.push(a.y, b.y, null);
    }
    traces.push({
      x: edgeX, y: edgeY, mode: "lines",
      line: { width: 1, color: "rgba(148,163,184,0.16)" },
      hoverinfo: "none", name: "Connections",
    });

    const routeX = [], routeY = [], midX = [], midY = [], midLbl = [], midHover = [];
    for (const seg of plan.tsp.segments) {
      const pathNodes = seg.via_path && seg.via_path.length ? seg.via_path : [seg.from_node, seg.to_node];
      pathNodes.forEach((n, idx) => {
        if (routeX.length && idx === 0) return;
        routeX.push(locMap[n].x);
        routeY.push(locMap[n].y);
      });
      const a = locMap[seg.from_node], b = locMap[seg.to_node];
      midX.push((a.x + b.x) / 2);
      midY.push((a.y + b.y) / 2);
      midLbl.push(`#${seg.step} (${seg.distance.toFixed(1)})`);
      midHover.push(`Leg ${seg.step}: ${seg.from_node} → ${seg.to_node}<br>Via: ${pathNodes.join(" → ")}<br>Distance: ${seg.distance.toFixed(2)}`);
    }

    if (routeX.length) {
      traces.push({
        x: routeX, y: routeY, mode: "lines",
        line: { width: 3.5, color: "#22d3ee" },
        hoverinfo: "skip", name: "TSP Tour",
      });
      traces.push({
        x: midX, y: midY, mode: "markers+text",
        marker: { size: 7, color: "#0ea5e9" },
        text: midLbl, textposition: "middle right",
        textfont: { color: "#67e8f9", size: 10 },
        hovertext: midHover, hovertemplate: "%{hovertext}<extra></extra>",
        name: "Route Segments",
      });
    }

    const depotName = plan.vehicle.starting_depot;
    const visitedSet = new Set(plan.target_destinations);
    const orderMap = {};
    plan.tsp.visit_order.forEach((n, i) => {
      if (n !== depotName && !(n in orderMap)) orderMap[n] = i;
    });

    const unvisited = locations.filter((l) => l.location_name !== depotName && !visitedSet.has(l.location_name));
    if (unvisited.length) {
      traces.push({
        x: unvisited.map((l) => l.x), y: unvisited.map((l) => l.y),
        mode: "markers+text", text: unvisited.map((l) => l.location_name),
        textposition: "bottom center", textfont: { color: "#64748b", size: 10 },
        marker: { size: 9, color: "#334155", line: { width: 1.5, color: "#64748b" } },
        name: "Unvisited",
      });
    }

    const visited = locations.filter((l) => visitedSet.has(l.location_name));
    if (visited.length) {
      traces.push({
        x: visited.map((l) => l.x), y: visited.map((l) => l.y),
        mode: "markers+text",
        text: visited.map((l) => `[${orderMap[l.location_name]}] ${l.location_name}`),
        textposition: "top center", textfont: { color: "#f8fafc", size: 11 },
        marker: { size: 14, color: "#3b82f6", line: { width: 2, color: "#bfdbfe" } },
        name: "Delivery Stops",
      });
    }

    const depot = locMap[depotName];
    if (depot) {
      traces.push({
        x: [depot.x], y: [depot.y], mode: "markers+text",
        text: [`DEPOT: ${depot.location_name}`], textposition: "top center",
        textfont: { color: "#22d3ee", size: 12 },
        marker: { size: 20, symbol: "diamond", color: "#06b6d4", line: { width: 2, color: "#fff" } },
        name: "Depot",
      });
    }

    Plotly.newPlot(divId, traces, { ...plotlyDarkLayout }, { responsive: true });
  }

  // ---------------- Render Each Page ----------------
  function renderDashboard() {
    const { parcels, locations, plan } = state.data;
    $("#dash-kpis").innerHTML = kpiHtml([
      { label: "Total Parcels", value: parcels.length, sub: "Active parcel batch" },
      { label: "Selected Parcels", value: plan.knapsack.selected_parcels.length, sub: `Priority Sum: ${plan.knapsack.total_priority}` },
      { label: "Rejected Parcels", value: plan.knapsack.rejected_parcels.length, sub: "Excluded by capacity" },
      { label: "Vehicle Capacity", value: `${plan.vehicle.max_capacity.toFixed(1)} kg`, sub: `ID: ${plan.vehicle.vehicle_id}` },
      { label: "Current Load", value: `${plan.vehicle.current_load.toFixed(1)} kg`, sub: `${plan.vehicle.utilization_pct.toFixed(1)}% utilized` },
      { label: "Delivery Locations", value: locations.length, sub: `Depot: ${plan.vehicle.starting_depot}` },
      { label: "Total Route Distance", value: plan.tsp.total_distance.toFixed(2), sub: "Euclidean sample units" },
      { label: "Algorithm Runtime", value: `${plan.total_execution_time_ms.toFixed(3)} ms`, sub: "All 5 stages combined" },
    ]);

    $("#dash-route-banner").innerHTML = `<strong>Optimized TSP Sequence:</strong> ${plan.tsp.visit_order.map(esc).join(" &rarr; ")}`;
    $("#dash-manifest-count").textContent = `${plan.knapsack.selected_parcels.length} items`;

    renderRoutePlot("dash-route-chart");

    Plotly.newPlot(
      "dash-timing-chart",
      [
        {
          x: ["Sort", "Knapsack", "Graph", "Dijkstra", "NN-TSP"],
          y: [
            plan.sorting.execution_time_ms,
            plan.knapsack.execution_time_ms,
            plan.graph.build_time_ms,
            plan.dijkstra.execution_time_ms,
            plan.tsp.execution_time_ms,
          ],
          type: "bar",
          marker: { color: ["#3b82f6", "#06b6d4", "#0284c7", "#38bdf8", "#818cf8"] },
        },
      ],
      {
        paper_bgcolor: "#0b1222",
        plot_bgcolor: "#0f172a",
        font: { color: "#cbd5e1", size: 11 },
        yaxis: { title: "ms", gridcolor: "#1e293b" },
        margin: { l: 42, r: 12, t: 16, b: 32 },
      },
      { responsive: true }
    );

    renderTable(
      $("#dash-selected-table"),
      [
        { label: "ID", key: "parcel_id" },
        { label: "Name", key: "parcel_name" },
        { label: "Destination", key: "destination" },
        { label: "Wt (kg)", render: (r) => r.weight.toFixed(1) },
        { label: "Prio", key: "priority" },
      ],
      plan.knapsack.selected_parcels
    );
  }

  function renderParcelManagement() {
    const { parcels, locations, plan } = state.data;
    const statusMap = {};
    plan.knapsack.selected_parcels.forEach((p) => (statusMap[p.parcel_id] = "Selected"));
    plan.knapsack.rejected_parcels.forEach((p) => (statusMap[p.parcel_id] = "Rejected"));

    const destSel = $("#filter-dest");
    const curDest = destSel.value;
    destSel.innerHTML = `<option value="">All Destinations</option>` +
      locations.map((l) => `<option value="${esc(l.location_name)}">${esc(l.location_name)}</option>`).join("");
    destSel.value = curDest;

    const q = $("#filter-search").value.trim().toLowerCase();
    const fDest = destSel.value;
    const fPrio = $("#filter-prio").value;
    const fDl = $("#filter-deadline").value ? parseInt($("#filter-deadline").value, 10) : null;

    const filtered = parcels.filter((p) => {
      if (q && !p.parcel_id.toLowerCase().includes(q) && !p.parcel_name.toLowerCase().includes(q) && !p.destination.toLowerCase().includes(q)) return false;
      if (fDest && p.destination !== fDest) return false;
      if (fPrio && String(p.priority) !== fPrio) return false;
      if (fDl && p.deadline > fDl) return false;
      return true;
    });

    $("#parcel-filter-count").textContent = `Showing ${filtered.length} of ${parcels.length}`;

    renderTable(
      $("#parcels-crud-table"),
      [
        { label: "ID", key: "parcel_id" },
        { label: "Name", key: "parcel_name" },
        { label: "Destination", key: "destination" },
        { label: "Weight", render: (r) => `${r.weight.toFixed(1)} kg` },
        { label: "Deadline", key: "deadline" },
        { label: "Priority", key: "priority" },
        { label: "Value", render: (r) => r.value.toLocaleString() },
        { label: "Plan Status", raw: true, render: (r) => statusBadge(statusMap[r.parcel_id] || r.status) },
        {
          label: "Actions",
          raw: true,
          render: (r) => `
            <div class="btn-row">
              <button class="btn btn-outline btn-sm" data-edit-parcel="${esc(r.parcel_id)}">Edit</button>
              <button class="btn btn-danger btn-sm" data-del-parcel="${esc(r.parcel_id)}">Delete</button>
            </div>`,
        },
      ],
      filtered
    );
  }

  function renderSorting() {
    const s = state.data.plan.sorting;
    $("#sorting-kpis").innerHTML = kpiHtml([
      { label: "Algorithm Used", value: "Merge Sort", sub: "Stable Divide & Conquer" },
      { label: "Execution Time", value: `${s.execution_time_ms.toFixed(4)} ms`, sub: "Measured via perf_counter" },
      { label: "Time Complexity", value: "O(n log n)", sub: "Best / Average / Worst" },
      { label: "Key Comparisons", value: s.comparisons, sub: s.space_complexity },
    ]);

    const cols = [
      { label: "ID", key: "parcel_id" },
      { label: "Name", key: "parcel_name" },
      { label: "Deadline", key: "deadline" },
      { label: "Priority", key: "priority" },
      { label: "Weight", render: (r) => `${r.weight.toFixed(1)} kg` },
      { label: "Destination", key: "destination" },
    ];
    renderTable($("#sort-orig-table"), cols, s.original_parcels);
    renderTable($("#sort-done-table"), cols, s.sorted_parcels);
  }

  function renderKnapsack() {
    const k = state.data.plan.knapsack;
    $("#knapsack-kpis").innerHTML = kpiHtml([
      { label: "Selected Parcels", value: k.selected_parcels.length, sub: `Rejected: ${k.rejected_parcels.length}` },
      { label: "Selected Weight", value: `${k.total_weight.toFixed(1)} kg`, sub: `Limit: ${k.capacity.toFixed(1)} kg` },
      { label: "Total Priority", value: k.total_priority, sub: "Maximized priority sum" },
      { label: "Total Value", value: k.total_value.toLocaleString(), sub: k.objective_label },
      { label: "DP Runtime", value: `${k.execution_time_ms.toFixed(3)} ms`, sub: `Table: ${k.table_shape[0]} x ${k.table_shape[1]}` },
    ]);

    const cols = [
      { label: "ID", key: "parcel_id" },
      { label: "Name", key: "parcel_name" },
      { label: "Destination", key: "destination" },
      { label: "Wt (kg)", render: (r) => r.weight.toFixed(1) },
      { label: "Prio", key: "priority" },
      { label: "Value", render: (r) => r.value.toLocaleString() },
    ];
    renderTable($("#knap-selected-table"), cols, k.selected_parcels);
    renderTable($("#knap-rejected-table"), cols, k.rejected_parcels);

    renderTable(
      $("#knap-bt-table"),
      [
        { label: "Row", key: "row_index" },
        { label: "Parcel", render: (r) => `${r.parcel_id} (${r.parcel_name})` },
        { label: "Wt", render: (r) => `${r.weight_kg} kg` },
        { label: "Prio", key: "priority" },
        { label: "Cap Before", render: (r) => `${r.capacity_before_kg} kg` },
        { label: "DP(i,c)", key: "dp_with_item" },
        { label: "DP(i-1,c)", key: "dp_without_item" },
        { label: "Decision", raw: true, render: (r) => statusBadge(r.decision) },
        { label: "Cap After", render: (r) => `${r.capacity_after_kg} kg` },
      ],
      k.backtrack_steps
    );

    Plotly.newPlot(
      "knap-heatmap-chart",
      [
        {
          z: k.dp_matrix,
          x: k.dp_col_labels,
          y: k.dp_row_labels,
          type: "heatmap",
          colorscale: "Teal",
        },
      ],
      {
        title: "0/1 Knapsack DP State Matrix Heatmap",
        paper_bgcolor: "#0b1222",
        plot_bgcolor: "#0f172a",
        font: { color: "#cbd5e1", size: 10 },
        xaxis: { title: "Capacity (kg)" },
        yaxis: { title: "Parcel Row" },
        margin: { l: 130, r: 20, t: 45, b: 45 },
      },
      { responsive: true }
    );

    const matrixCols = [{ label: "Parcel \\ Cap", key: "rowLabel" }].concat(
      k.dp_col_labels.map((lbl, idx) => ({ label: lbl, key: `c_${idx}` }))
    );
    const matrixRows = k.dp_matrix.map((row, rIdx) => {
      const obj = { rowLabel: k.dp_row_labels[rIdx] };
      row.forEach((v, cIdx) => (obj[`c_${cIdx}`] = v));
      return obj;
    });
    renderTable($("#knap-matrix-table"), matrixCols, matrixRows);
  }

  function renderLocations() {
    const { locations, settings } = state.data;
    renderTable(
      $("#locations-table"),
      [
        { label: "ID", key: "location_id" },
        { label: "Name", key: "location_name" },
        { label: "X", key: "x" },
        { label: "Y", key: "y" },
        {
          label: "Role",
          raw: true,
          render: (r) =>
            r.location_name === settings.starting_depot
              ? `<span class="badge">Active Depot</span>`
              : "Delivery Stop",
        },
        {
          label: "Action",
          raw: true,
          render: (r) =>
            r.location_name === settings.starting_depot
              ? `<span class="muted">In Use</span>`
              : `<button class="btn btn-danger btn-sm" data-del-loc="${esc(r.location_name)}">Delete</button>`,
        },
      ],
      locations
    );
  }

  function renderGraphPage() {
    const g = state.data.plan.graph;
    $("#graph-kpis").innerHTML = kpiHtml([
      { label: "Vertices (V)", value: g.stats.vertices, sub: "Depot + Delivery Points" },
      { label: "Edges (E)", value: g.stats.edges, sub: `Topology: ${g.mode.toUpperCase()}` },
      { label: "Average Degree", value: g.stats.avg_degree, sub: `Density: ${g.stats.density}` },
      { label: "Build Time", value: `${g.build_time_ms.toFixed(4)} ms`, sub: "Euclidean distances" },
    ]);
    renderGraphPlot("graph-vis-chart");
    renderTable(
      $("#graph-edges-table"),
      [
        { label: "Vertex A", key: "from" },
        { label: "Vertex B", key: "to" },
        { label: "Euclidean Weight", render: (r) => r.weight.toFixed(4) },
      ],
      g.edges
    );
  }

  function renderDijkstraPage() {
    const d = state.data.plan.dijkstra;
    $("#dijkstra-kpis").innerHTML = kpiHtml([
      { label: "Starting Depot", value: d.start_node, sub: "Source vertex" },
      { label: "Execution Time", value: `${d.execution_time_ms.toFixed(4)} ms`, sub: "Binary min-heap Dijkstra" },
      { label: "Time Complexity", value: "O((V + E) log V)", sub: "Implemented from scratch" },
    ]);

    const sel = $("#dijkstra-target-select");
    const targets = d.table.filter((r) => r.destination !== d.start_node).map((r) => r.destination);
    const prev = sel.value;
    sel.innerHTML = targets.map((t) => `<option value="${esc(t)}">${esc(t)}</option>`).join("");
    sel.value = targets.includes(prev) ? prev : (targets[0] || "");

    renderGraphPlot("dijkstra-vis-chart", sel.value || null);

    renderTable(
      $("#dijkstra-paths-table"),
      [
        { label: "Destination", key: "destination" },
        { label: "Shortest Distance", render: (r) => (r.distance === null ? "Unreachable" : r.distance.toFixed(4)) },
        { label: "Hops", key: "hops" },
        { label: "Shortest Path", render: (r) => (r.path.length ? r.path.join(" → ") : "None") },
      ],
      d.table
    );

    renderTable(
      $("#dijkstra-steps-table"),
      [
        { label: "Step", key: "step" },
        { label: "Settled Vertex", key: "settled_vertex" },
        { label: "Dist", key: "distance_from_depot" },
        { label: "Relaxed Neighbors", key: "relaxed_neighbors" },
      ],
      d.steps
    );
  }

  function renderTSPPage() {
    const t = state.data.plan.tsp;
    $("#tsp-kpis").innerHTML = kpiHtml([
      { label: "Total Route Distance", value: t.total_distance.toFixed(2), sub: "Sample X/Y Euclidean units" },
      { label: "Selected Stops", value: state.data.plan.target_destinations.length, sub: "Each stop visited once" },
      { label: "Closed Tour", value: t.returned_to_depot ? "Yes" : "No", sub: `Depot: ${t.depot}` },
      { label: "TSP Runtime", value: `${t.execution_time_ms.toFixed(4)} ms`, sub: "Nearest Neighbor Heuristic" },
    ]);
    $("#tsp-route-banner").innerHTML = `<strong>Delivery Sequence:</strong> ${t.visit_order.map(esc).join(" &rarr; ")}`;
    renderRoutePlot("tsp-vis-chart");

    renderTable(
      $("#tsp-segments-table"),
      [
        { label: "Leg", key: "step" },
        { label: "From", key: "from_node" },
        { label: "To", key: "to_node" },
        { label: "Distance", render: (r) => r.distance.toFixed(4) },
        { label: "Cumulative", render: (r) => r.cumulative_distance.toFixed(4) },
        { label: "Shortest Path Via", render: (r) => r.via_path.join(" → ") },
      ],
      t.segments
    );
  }

  async function loadBenchmarks() {
    try {
      state.benchmarks = await api("/api/benchmarks");
      renderPerformance();
    } catch (err) {
      toast(err.message, true);
    }
  }

  function renderPerformance() {
    if (!state.benchmarks) return;
    const { parcel_benchmarks: p, location_benchmarks: l, complexity_summary, optimization_strategies } = state.benchmarks;

    Plotly.newPlot(
      "perf-parcel-chart",
      [
        { x: p.map((r) => r.parcel_count), y: p.map((r) => r.sorting_ms), name: "Merge Sort O(n log n)", mode: "lines+markers", line: { color: "#3b82f6", width: 2.5 } },
        { x: p.map((r) => r.parcel_count), y: p.map((r) => r.knapsack_ms), name: "0/1 Knapsack DP O(nW)", mode: "lines+markers", line: { color: "#22d3ee", width: 2.5 } },
        { x: p.map((r) => r.parcel_count), y: p.map((r) => r.total_ms), name: "Total Pipeline", mode: "lines+markers", line: { color: "#f8fafc", width: 2.5 } },
      ],
      {
        ...plotlyDarkLayout,
        xaxis: { title: "Parcel Count (n)", gridcolor: "#1e293b" },
        yaxis: { title: "Mean Execution Time (ms)", gridcolor: "#1e293b" },
      },
      { responsive: true }
    );

    Plotly.newPlot(
      "perf-loc-chart",
      [
        { x: l.map((r) => r.location_count), y: l.map((r) => r.graph_ms), name: "Graph Build", mode: "lines+markers", line: { color: "#3b82f6", width: 2.5 } },
        { x: l.map((r) => r.location_count), y: l.map((r) => r.dijkstra_ms), name: "Dijkstra (Depot)", mode: "lines+markers", line: { color: "#22d3ee", width: 2.5 } },
        { x: l.map((r) => r.location_count), y: l.map((r) => r.tsp_ms), name: "Nearest Neighbor TSP", mode: "lines+markers", line: { color: "#a855f7", width: 2.5 } },
      ],
      {
        ...plotlyDarkLayout,
        xaxis: { title: "Delivery Locations (V)", gridcolor: "#1e293b" },
        yaxis: { title: "Mean Execution Time (ms)", gridcolor: "#1e293b" },
      },
      { responsive: true }
    );

    renderTable(
      $("#perf-parcel-table"),
      [
        { label: "Parcels (n)", key: "parcel_count" },
        { label: "Locations", key: "location_count" },
        { label: "Sort (ms)", key: "sorting_ms" },
        { label: "Knapsack (ms)", key: "knapsack_ms" },
        { label: "Graph (ms)", key: "graph_ms" },
        { label: "Dijkstra (ms)", key: "dijkstra_ms" },
        { label: "TSP (ms)", key: "tsp_ms" },
        { label: "Total (ms)", key: "total_ms" },
      ],
      p
    );

    renderTable(
      $("#perf-complexity-table"),
      [
        { label: "Algorithm", key: "Algorithm" },
        { label: "Best", key: "Best" },
        { label: "Worst", key: "Worst" },
        { label: "Space", key: "Space" },
      ],
      complexity_summary
    );

    renderTable(
      $("#perf-opt-table"),
      [
        { label: "Bottleneck", key: "Bottleneck" },
        { label: "Mitigation", key: "Mitigation" },
      ],
      optimization_strategies
    );
  }

  async function loadDocs() {
    try {
      state.docs = await api("/api/documentation");
      renderDocs();
    } catch (err) {
      toast(err.message, true);
    }
  }

  function renderDocs() {
    if (!state.docs) return;
    const d = state.docs;

    $("#doc-tab-p1").innerHTML = `
      <h3>Problem Statement</h3>
      <p>${esc(d.problem_design.problem_statement)}</p>
      <h3>Objectives</h3>
      <ul>${d.problem_design.objectives.map((o) => `<li>${esc(o)}</li>`).join("")}</ul>
      <h3>System Architecture Diagram</h3>
      <img src="${esc(d.diagrams.architecture)}?t=${Date.now()}" alt="Architecture Diagram" class="doc-img" />
      <h3>Algorithmic Workflow Flowchart</h3>
      <img src="${esc(d.diagrams.flowchart)}?t=${Date.now()}" alt="Flowchart" class="doc-img" />
    `;

    $("#doc-tab-pseudo").innerHTML =
      `<h3>Algorithm Selection Justification</h3>` +
      d.problem_design.algorithm_justifications
        .map(([t, r]) => `<p><strong>${esc(t)}:</strong> ${esc(r)}</p>`)
        .join("") +
      `<h3>Pseudocode</h3>` +
      Object.entries(d.pseudocode)
        .map(([name, code]) => `<h4>${esc(name)}</h4><pre class="code-block">${esc(code)}</pre>`)
        .join("");

    $("#doc-tab-ds").innerHTML = `
      <h3>Data Structures Used</h3>
      <div class="table-wrap mb-1"><table>
        <thead><tr><th>Data Structure</th><th>Role</th></tr></thead>
        <tbody>${d.problem_design.data_structures.map(([n, desc]) => `<tr><td>${esc(n)}</td><td>${esc(desc)}</td></tr>`).join("")}</tbody>
      </table></div>
      <h3>Asymptotic Complexity Comparison</h3>
      <div class="table-wrap"><table>
        <thead><tr><th>Algorithm</th><th>Best</th><th>Average</th><th>Worst</th><th>Space</th><th>Notes</th></tr></thead>
        <tbody>${d.complexity_summary.map((c) => `<tr><td>${esc(c.Algorithm)}</td><td>${esc(c.Best)}</td><td>${esc(c.Average)}</td><td>${esc(c.Worst)}</td><td>${esc(c.Space)}</td><td>${esc(c.Notes)}</td></tr>`).join("")}</tbody>
      </table></div>
    `;

    $("#doc-tab-p5").innerHTML = `
      <h3>15. Advantages</h3>
      <ul>${d.advantages.map((a) => `<li>${esc(a)}</li>`).join("")}</ul>
      <h3>16. Limitations</h3>
      <ul>${d.limitations.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
      <h3>17. Future Improvements</h3>
      <ul>${d.future_improvements.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>
      <h3>18. Conclusion</h3>
      <p>CourierIQ integrates Merge Sort, 0/1 Knapsack DP, Euclidean weighted graphs, Dijkstra shortest paths, and Nearest Neighbor TSP approximation into a verified, benchmarked courier planning web platform.</p>
      <h3>19. References</h3>
      <ol>${d.references.map((r) => `<li>${esc(r)}</li>`).join("")}</ol>
    `;
  }

  function renderAll() {
    syncSidebarControls();
    renderDashboard();
    renderParcelManagement();
    renderSorting();
    renderKnapsack();
    renderLocations();
    renderGraphPage();
    renderDijkstraPage();
    renderTSPPage();
  }

  // ---------------- Modal & Event Bindings ----------------
  function openParcelModal(mode, parcel = null) {
    const { locations, parcels, settings } = state.data;
    const destOpts = locations
      .filter((l) => l.location_name !== settings.starting_depot)
      .map((l) => l.location_name);
    const allOpts = destOpts.length ? destOpts : locations.map((l) => l.location_name);
    $("#p-dest").innerHTML = allOpts.map((n) => `<option value="${esc(n)}">${esc(n)}</option>`).join("");

    $("#parcel-edit-mode").value = mode;
    if (mode === "edit" && parcel) {
      $("#parcel-modal-title").textContent = `Edit Parcel ${parcel.parcel_id}`;
      $("#p-id").value = parcel.parcel_id;
      $("#p-id").readOnly = true;
      $("#p-name").value = parcel.parcel_name;
      $("#p-dest").value = parcel.destination;
      $("#p-weight").value = parcel.weight;
      $("#p-deadline").value = parcel.deadline;
      $("#p-priority").value = String(parcel.priority);
      $("#p-value").value = parcel.value;
      $("#p-status").value = parcel.status;
    } else {
      $("#parcel-modal-title").textContent = "Add New Parcel";
      $("#p-id").value = `PCL-${String(parcels.length + 1).padStart(3, "0")}`;
      $("#p-id").readOnly = false;
      $("#p-name").value = "";
      $("#p-weight").value = "2.5";
      $("#p-deadline").value = "2";
      $("#p-priority").value = "4";
      $("#p-value").value = "2500";
      $("#p-status").value = "Pending";
    }
    $("#parcel-modal").classList.remove("hidden");
  }

  function closeParcelModal() {
    $("#parcel-modal").classList.add("hidden");
  }

  function bindEvents() {
    $("#menu-toggle").addEventListener("click", () => $("#sidebar").classList.toggle("open"));

    $("#nav-list").addEventListener("click", (e) => {
      const link = e.target.closest(".nav-item");
      if (!link) return;
      e.preventDefault();
      window.location.hash = link.dataset.page;
      navigateTo(link.dataset.page);
    });

    $("#ctrl-capacity").addEventListener("input", (e) => {
      const val = e.target.value;
      $("#ctrl-cap-val").textContent = Number(val).toFixed(1);
      $("#knap-cap-slider").value = val;
      $("#knap-cap-label").textContent = `${Number(val).toFixed(1)} kg`;
      clearTimeout(state.capTimer);
      state.capTimer = setTimeout(() => pushSettings({ max_capacity: parseFloat(val) }), 180);
    });

    $("#knap-cap-slider").addEventListener("input", (e) => {
      const val = e.target.value;
      $("#ctrl-capacity").value = val;
      $("#ctrl-cap-val").textContent = Number(val).toFixed(1);
      $("#knap-cap-label").textContent = `${Number(val).toFixed(1)} kg`;
      clearTimeout(state.capTimer);
      state.capTimer = setTimeout(() => pushSettings({ max_capacity: parseFloat(val) }), 180);
    });

    ["#ctrl-vehicle-id", "#ctrl-depot", "#ctrl-objective", "#ctrl-graph-mode", "#ctrl-return-depot"].forEach((id) => {
      $(id).addEventListener("change", () => pushSettings());
    });

    $("#btn-reset-data").addEventListener("click", async () => {
      try {
        state.data = await api("/api/reset", { method: "POST" });
        renderAll();
        toast("Reset to default sample dataset.");
      } catch (err) {
        toast(err.message, true);
      }
    });

    ["#filter-search", "#filter-dest", "#filter-prio", "#filter-deadline"].forEach((id) => {
      $(id).addEventListener("input", renderParcelManagement);
      $(id).addEventListener("change", renderParcelManagement);
    });

    $("#btn-open-add-parcel").addEventListener("click", () => openParcelModal("add"));
    $("#parcel-modal-close").addEventListener("click", closeParcelModal);
    $("#parcel-modal-cancel").addEventListener("click", closeParcelModal);

    $("#parcel-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const mode = $("#parcel-edit-mode").value;
      const pid = $("#p-id").value.trim();
      const payload = {
        parcel_id: pid,
        parcel_name: $("#p-name").value.trim(),
        destination: $("#p-dest").value,
        weight: parseFloat($("#p-weight").value),
        deadline: parseInt($("#p-deadline").value, 10),
        priority: parseInt($("#p-priority").value, 10),
        value: parseFloat($("#p-value").value),
        status: $("#p-status").value,
      };
      try {
        const url = mode === "edit" ? `/api/parcels/${encodeURIComponent(pid)}` : "/api/parcels";
        const method = mode === "edit" ? "PUT" : "POST";
        state.data = await api(url, {
          method,
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        closeParcelModal();
        renderAll();
        toast(mode === "edit" ? `Updated parcel ${pid}` : `Added parcel ${pid}`);
      } catch (err) {
        toast(err.message, true);
      }
    });

    $("#parcels-crud-table").addEventListener("click", async (e) => {
      const editBtn = e.target.closest("[data-edit-parcel]");
      if (editBtn) {
        const parcel = state.data.parcels.find((p) => p.parcel_id === editBtn.dataset.editParcel);
        if (parcel) openParcelModal("edit", parcel);
        return;
      }
      const delBtn = e.target.closest("[data-del-parcel]");
      if (delBtn) {
        const pid = delBtn.dataset.delParcel;
        try {
          state.data = await api(`/api/parcels/${encodeURIComponent(pid)}`, { method: "DELETE" });
          renderAll();
          toast(`Deleted parcel ${pid}`);
        } catch (err) {
          toast(err.message, true);
        }
      }
    });

    $("#parcel-csv-input").addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const form = new FormData();
      form.append("file", file);
      try {
        state.data = await api("/api/parcels/import", { method: "POST", body: form });
        renderAll();
        toast(`Imported parcels from ${file.name}`);
      } catch (err) {
        toast(err.message, true);
      }
      e.target.value = "";
    });

    $("#loc-csv-input").addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const form = new FormData();
      form.append("file", file);
      try {
        state.data = await api("/api/locations/import", { method: "POST", body: form });
        renderAll();
        toast(`Imported locations from ${file.name}`);
      } catch (err) {
        toast(err.message, true);
      }
      e.target.value = "";
    });

    $("#add-location-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = {
        location_id: $("#loc-id").value.trim(),
        location_name: $("#loc-name").value.trim(),
        x: parseFloat($("#loc-x").value),
        y: parseFloat($("#loc-y").value),
        is_depot: false,
      };
      try {
        state.data = await api("/api/locations", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        e.target.reset();
        renderAll();
        toast(`Added location ${payload.location_name}`);
      } catch (err) {
        toast(err.message, true);
      }
    });

    $("#locations-table").addEventListener("click", async (e) => {
      const btn = e.target.closest("[data-del-loc]");
      if (!btn) return;
      const name = btn.dataset.delLoc;
      try {
        state.data = await api(`/api/locations/${encodeURIComponent(name)}`, { method: "DELETE" });
        renderAll();
        toast(`Deleted location ${name}`);
      } catch (err) {
        toast(err.message, true);
      }
    });

    $("#dijkstra-target-select").addEventListener("change", (e) => {
      renderGraphPlot("dijkstra-vis-chart", e.target.value);
    });

    $("#btn-run-benchmarks").addEventListener("click", async () => {
      const btn = $("#btn-run-benchmarks");
      btn.disabled = true;
      btn.textContent = "Running...";
      try {
        state.benchmarks = await api("/api/benchmarks/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            trials: parseInt($("#bench-trials").value, 10) || 5,
            capacity: parseFloat($("#bench-cap").value) || 40.0,
          }),
        });
        renderPerformance();
        toast("Benchmarks completed and saved to CSV.");
      } catch (err) {
        toast(err.message, true);
      } finally {
        btn.disabled = false;
        btn.textContent = "Run Live Benchmarks";
      }
    });

    async function handleGeneratePdf(downloadAfter = false) {
      try {
        toast("Compiling 19-section PDF report...");
        await api("/api/report/generate", { method: "POST" });
        toast("PDF report ready.");
        if (downloadAfter) window.location.href = "/api/report/download";
      } catch (err) {
        toast(err.message, true);
      }
    }

    $("#btn-gen-pdf").addEventListener("click", () => handleGeneratePdf(false));
    $("#top-pdf-btn").addEventListener("click", () => handleGeneratePdf(true));
  }

  async function init() {
    setupTabs();
    bindEvents();
    try {
      state.data = await api("/api/state");
      renderAll();
      const initialHash = window.location.hash.replace("#", "");
      if (initialHash && $(`#page-${initialHash}`)) {
        navigateTo(initialHash);
      }
    } catch (err) {
      toast(`Failed to load CourierIQ state: ${err.message}`, true);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
