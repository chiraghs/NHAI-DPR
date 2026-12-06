if (!Object.hasOwn(HTMLElement.prototype, "popover")) {
  import("https://unpkg.com/@oddbird/popover-polyfill@latest/dist/popover.min.js");
}

const API_BASE = "http://localhost:8000/api/v1";

const DEFAULT_OBSERVATIONS = [
  {
    id: "OBS-0042",
    category: "Technical schedule",
    severity: "Major",
    title: "Bridge chainage mismatch",
    finding: "Schedule lists Minor Bridge at 45+200; GAD shows 45+320.",
    evidence: [
      { doc: "TechSchedule.pdf", page: 4, ref: "Table 2, row 7", value: "45+200", bbox: [112.4, 340.0, 298.6, 358.2] },
      { doc: "GAD_12.pdf", page: 1, ref: "Title block", value: "45+320", bbox: [410.0, 680.5, 535.2, 702.0] },
    ],
    requirement: "NHAI/IRC reference, clause",
    suggested_action: "Reconcile with survey; correct the schedule or drawing.",
    confidence: 0.93,
    status: "Pending officer review",
  },
  {
    id: "OBS-0043",
    category: "BOQ & Estimate",
    severity: "Critical",
    title: "BOQ line-item arithmetic mismatch",
    finding: "Item 4.02 (DBM): 12,400 cum × ₹8,450 = ₹10,47,80,000, but stated amount is ₹11,47,80,000.",
    evidence: [
      { doc: "BOQ_Civil.pdf", page: 11, ref: "Item 4.02, row 14", value: "qty=12400, rate=8450, amount=114780000", bbox: [72.0, 412.0, 520.0, 430.0] },
    ],
    requirement: "MoRTH / NHAI BOQ Arithmetic Check",
    suggested_action: "Recalculate line-item amount and revise BOQ abstract.",
    confidence: 0.99,
    status: "Pending officer review",
  },
  {
    id: "OBS-0044",
    category: "Chainage",
    severity: "Minor",
    title: "Chainage gap between segments",
    finding: "Gap of 150.0 m between Package-I end (24+500) and Package-II start (24+650).",
    evidence: [
      { doc: "MainReport_Ch2.pdf", page: 8, ref: "Table 2.1", value: "24+500", bbox: [90.0, 210.0, 220.0, 226.0] },
      { doc: "MainReport_Ch2.pdf", page: 8, ref: "Table 2.1", value: "24+650", bbox: [90.0, 230.0, 220.0, 246.0] },
    ],
    requirement: "NHAI DPR Continuous Chainage",
    suggested_action: "Document chainage equation for existing ROB approach.",
    confidence: 0.96,
    status: "Pending officer review",
  },
];

let observations = structuredClone(DEFAULT_OBSERVATIONS);
let selectedId = observations[0].id;
const auditEntries = [];

function setupResponsiveNav() {
  const header = document.querySelector(".site-header");
  const inner = header?.querySelector(".header-inner");
  const menu = document.getElementById("site-menu");
  if (!header || !inner || !menu) return;

  let lastCollapsedWidth = 0;

  const measure = () => {
    const isWide = header.classList.contains("is-wide");
    if (!isWide && header.clientWidth <= lastCollapsedWidth) return;

    const wasOpen = !isWide && menu.matches(":popover-open");
    header.classList.add("is-measuring", "is-wide");
    menu.removeAttribute("popover");

    if (inner.scrollWidth <= inner.clientWidth) {
      header.classList.add("is-wide");
    } else {
      header.classList.remove("is-wide");
      menu.setAttribute("popover", "auto");
      lastCollapsedWidth = header.clientWidth;
      if (wasOpen) menu.showPopover();
    }

    requestAnimationFrame(() => header.classList.remove("is-measuring"));
  };

  const observer = new ResizeObserver(measure);
  observer.observe(header);
  observer.observe(menu);
  measure();
}

function classifyLocally(filename) {
  const name = filename.toLowerCase();
  if (name.includes("boq")) return "boq";
  if (name.includes("estimate") || name.includes("cost")) return "estimate";
  if (name.includes("schedule") || name.includes("annex")) return "technical_schedule";
  if (name.includes("gad") || name.includes("drawing") || name.endsWith(".dxf")) return "drawing";
  if (name.includes("survey") || name.includes("traffic") || name.includes("soil")) return "survey_investigation";
  if (name.includes("chapter") || name.includes("dpr") || name.includes("report")) return "report_chapter";
  return "unknown";
}

function updateCounts() {
  const counts = { Critical: 0, Major: 0, Minor: 0, Reviewed: 0 };
  for (const obs of observations) {
    if (obs.severity in counts) counts[obs.severity] += 1;
    if (obs.status !== "Pending officer review") counts.Reviewed += 1;
  }
  document.getElementById("count-critical").textContent = String(counts.Critical);
  document.getElementById("count-major").textContent = String(counts.Major);
  document.getElementById("count-minor").textContent = String(counts.Minor);
  document.getElementById("count-reviewed").textContent = String(counts.Reviewed);
}

function renderTable() {
  const tbody = document.getElementById("findings-tbody");
  const query = document.getElementById("search-input").value.trim().toLowerCase();
  const sev = document.getElementById("severity-filter").value;

  const filtered = observations.filter((obs) => {
    const matchesSev = sev === "All" || obs.severity === sev;
    const blob = `${obs.id} ${obs.category} ${obs.title} ${obs.finding}`.toLowerCase();
    return matchesSev && (query === "" || blob.includes(query));
  });

  tbody.innerHTML = "";
  for (const obs of filtered) {
    const tr = document.createElement("tr");
    tr.setAttribute("aria-selected", String(obs.id === selectedId));
    tr.innerHTML = `
      <td><code>${obs.id}</code></td>
      <td><span class="sev-badge sev-${obs.severity}">${obs.severity}</span></td>
      <td>${obs.category}</td>
      <td><strong>${obs.title}</strong><br><small>${obs.finding}</small></td>
      <td>${Math.round(obs.confidence * 100)}%</td>
      <td>${obs.status}</td>
    `;
    tr.addEventListener("click", () => {
      selectedId = obs.id;
      renderTable();
      renderEvidence();
    });
    tbody.appendChild(tr);
  }
}

function renderEvidence() {
  const panel = document.getElementById("evidence-detail");
  const obs = observations.find((item) => item.id === selectedId) ?? observations[0];
  if (!obs) return;

  const cards = obs.evidence
    .map(
      (ev) => `
      <div class="evidence-box">
        <p class="doc-name">${ev.doc} &middot; Page ${ev.page}</p>
        <p>Ref: ${ev.ref ?? "—"}</p>
        <p>Extracted: <code>${ev.value}</code></p>
        ${ev.bbox ? `<span class="bbox-chip">bbox: [${ev.bbox.join(", ")}]</span>` : ""}
      </div>
    `
    )
    .join("");

  panel.innerHTML = `
    <div class="section-top">
      <div>
        <span class="sev-badge sev-${obs.severity}">${obs.severity}</span>
        <code>${obs.id}</code>
        <h3>${obs.title}</h3>
      </div>
      <span class="pill pill-neutral">${obs.status}</span>
    </div>
    <p>${obs.finding}</p>
    <div class="evidence-cards">${cards}</div>
    <p><strong>Requirement:</strong> ${obs.requirement}</p>
    <p><strong>Suggested Action:</strong> ${obs.suggested_action}</p>
  `;
}

function recordAudit(message) {
  const log = document.getElementById("audit-log");
  auditEntries.unshift(`${new Date().toLocaleTimeString()} — ${message}`);
  log.innerHTML = auditEntries.map((entry) => `<li>${entry}</li>`).join("");
}

function setupReviewActions() {
  const updateStatus = async (status) => {
    const obs = observations.find((item) => item.id === selectedId);
    if (!obs) return;
    obs.status = status;
    recordAudit(`${obs.id} marked "${status}"`);
    updateCounts();
    renderTable();
    renderEvidence();

    try {
      await fetch(`${API_BASE}/observations/${obs.id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      });
    } catch {
      // Offline preview mode keeps local state updated
    }
  };

  document.getElementById("btn-accept")?.addEventListener("click", () => updateStatus("Accepted"));
  document.getElementById("btn-reject")?.addEventListener("click", () => updateStatus("Rejected"));
  document.getElementById("btn-save-comment")?.addEventListener("click", () => {
    const box = document.getElementById("officer-comment");
    const note = box.value.trim();
    if (!note) return;
    recordAudit(`${selectedId} note: "${note}"`);
    box.value = "";
  });
}

function setupUploadPreview() {
  const input = document.getElementById("dpr-files");
  const summary = document.getElementById("upload-summary");
  const list = document.getElementById("classified-files");
  if (!input || !summary || !list) return;

  input.addEventListener("change", () => {
    const files = Array.from(input.files ?? []);
    summary.textContent = files.length
      ? `${files.length} file(s) staged and classified.`
      : "No files selected.";
    list.innerHTML = files
      .map(
        (file) =>
          `<li class="classified-item"><span>${file.name}</span><span class="pill pill-neutral">${classifyLocally(file.name)}</span></li>`
      )
      .join("");
  });
}

function setupExports() {
  const download = (filename, content, type) => {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  document.getElementById("export-json-btn")?.addEventListener("click", () => {
    download("nhai_dpr_observations.json", JSON.stringify(observations, null, 2), "application/json");
  });

  document.getElementById("export-csv-btn")?.addEventListener("click", () => {
    const header = "id,severity,category,title,finding,status";
    const rows = observations.map((o) =>
      [o.id, o.severity, o.category, o.title, o.finding, o.status]
        .map((v) => `"${String(v).replaceAll('"', '""')}"`)
        .join(",")
    );
    download("nhai_dpr_observations.csv", [header, ...rows].join("\n"), "text/csv");
  });
}

async function syncBackend() {
  const statusEl = document.getElementById("api-status");
  try {
    const res = await fetch(`${API_BASE}/observations`, { signal: AbortSignal.timeout(2000) });
    if (!res.ok) throw new Error("API error");
    const data = await res.json();
    if (Array.isArray(data) && data.length > 0) {
      observations = data;
      selectedId = observations[0].id;
    }
    statusEl.textContent = "API: Connected";
    statusEl.className = "pill pill-green";
  } catch {
    statusEl.textContent = "API: Offline Preview";
    statusEl.className = "pill pill-neutral";
  }
  updateCounts();
  renderTable();
  renderEvidence();
}

setupResponsiveNav();
setupUploadPreview();
setupReviewActions();
setupExports();
document.getElementById("search-input")?.addEventListener("input", renderTable);
document.getElementById("severity-filter")?.addEventListener("change", renderTable);
syncBackend();
