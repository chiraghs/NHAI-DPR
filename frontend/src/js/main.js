import { fetchCapabilities, fetchDocuments, fetchObservations, getExportUrl, submitReviewAction, uploadDprFiles } from "./api.js";
import { DEFAULT_OBSERVATIONS } from "./config.js";
import { renderEvidencePanel } from "./evidence.js";

if (!Object.hasOwn(HTMLElement.prototype, "popover")) {
  import("https://unpkg.com/@oddbird/popover-polyfill@latest/dist/popover.min.js");
}

let observations = structuredClone(DEFAULT_OBSERVATIONS);
let selectedId = observations[0].id;
let backendOnline = false;
let docMap = {};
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
  renderEvidencePanel(panel, obs, { docMap, online: backendOnline });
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
    const note = document.getElementById("officer-comment")?.value.trim() ?? "";
    obs.status = status;
    recordAudit(`${obs.id} marked "${status}"`);
    updateCounts();
    renderTable();
    renderEvidence();

    try {
      await submitReviewAction(obs.id, status, note);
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

  input.addEventListener("change", async () => {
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

    if (backendOnline && files.length > 0) {
      try {
        const res = await uploadDprFiles("NH-48-KA-04", files);
        summary.textContent = `Processed ${res.files_processed} file(s); ${res.observations_generated} observation(s) generated.`;
        await syncBackend();
      } catch {
        // Keep local classification preview if upload fails
      }
    }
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
    if (backendOnline) {
      window.open(getExportUrl("json"), "_blank");
      return;
    }
    download("nhai_dpr_observations.json", JSON.stringify(observations, null, 2), "application/json");
  });

  document.getElementById("export-csv-btn")?.addEventListener("click", () => {
    if (backendOnline) {
      window.open(getExportUrl("csv"), "_blank");
      return;
    }
    const header = "id,severity,category,title,finding,status";
    const rows = observations.map((o) =>
      [o.id, o.severity, o.category, o.title, o.finding, o.status]
        .map((v) => `"${String(v).replaceAll('"', '""')}"`)
        .join(",")
    );
    download("nhai_dpr_observations.csv", [header, ...rows].join("\n"), "text/csv");
  });

  document.getElementById("export-xlsx-btn")?.addEventListener("click", () => {
    if (backendOnline) {
      window.open(getExportUrl("xlsx"), "_blank");
    } else {
      recordAudit("XLSX export requires the FastAPI backend to be running.");
    }
  });
}

async function syncBackend() {
  const statusEl = document.getElementById("api-status");
  const ocrEl = document.getElementById("ocr-status");
  try {
    const data = await fetchObservations();
    if (Array.isArray(data) && data.length > 0) {
      observations = data;
      selectedId = observations[0].id;
    }
    try {
      const docs = await fetchDocuments();
      docMap = Object.fromEntries((docs || []).map((d) => [d.filename, d.doc_id]));
    } catch {
      docMap = {};
    }
    if (ocrEl) {
      try {
        const caps = await fetchCapabilities();
        ocrEl.textContent = caps.ocr ? "OCR: available" : "OCR: off";
        ocrEl.className = caps.ocr ? "pill pill-green" : "pill pill-neutral";
      } catch {
        ocrEl.textContent = "OCR: off";
        ocrEl.className = "pill pill-neutral";
      }
    }
    backendOnline = true;
    statusEl.textContent = "API: Connected";
    statusEl.className = "pill pill-green";
  } catch {
    backendOnline = false;
    docMap = {};
    if (ocrEl) {
      ocrEl.textContent = "OCR: off";
      ocrEl.className = "pill pill-neutral";
    }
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
