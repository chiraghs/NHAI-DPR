import { getEvidenceImageUrl } from "./api.js";

function isExcelEvidence(ev) {
  const name = (ev.doc || "").toLowerCase();
  return name.endsWith(".xlsx") || name.endsWith(".xls") || (ev.ref || "").includes("!");
}

function isPdfEvidence(ev) {
  return (ev.doc || "").toLowerCase().endsWith(".pdf");
}

function formatExcelRef(ref) {
  if (!ref) return "Sheet/Cell unavailable";
  if (ref.includes("!")) {
    const [sheet, cell] = ref.split("!");
    return `Sheet: ${sheet} · Cell: ${cell}`;
  }
  return ref;
}

export function renderEvidencePanel(panel, obs, options = {}) {
  if (!panel || !obs) return;
  const { docMap = {}, online = false } = options;

  const cards = (obs.evidence || [])
    .map((ev) => {
      if (isExcelEvidence(ev)) {
        return `
        <div class="evidence-box">
          <p class="doc-name">${ev.doc}</p>
          <p class="excel-ref-chip">${formatExcelRef(ev.ref)}</p>
          <p>Extracted: <code>${ev.value}</code></p>
        </div>
      `;
      }

      const docId = ev.doc_id || docMap[ev.doc];
      const showImage = online && isPdfEvidence(ev) && docId;
      const imageHtml = showImage
        ? `<img class="evidence-page-img" src="${getEvidenceImageUrl(docId, ev.page, ev.bbox)}" alt="${ev.doc} page ${ev.page} evidence highlight" loading="lazy">`
        : `<div class="evidence-img-placeholder"><span>Page image available once PDF is uploaded</span></div>`;

      return `
      <div class="evidence-box evidence-pdf-layout">
        <div class="evidence-meta">
          <p class="doc-name">${ev.doc} &middot; Page ${ev.page}</p>
          <p>Ref: ${ev.ref ?? "—"}</p>
          <p>Extracted: <code>${ev.value}</code></p>
          ${ev.extraction_method === "ocr" ? `<span class="pill pill-saffron">OCR, confidence ${Math.round((ev.ocr_confidence ?? obs.confidence ?? 0) * 100)}%</span>` : ""}
          ${ev.bbox ? `<span class="bbox-chip">bbox: [${ev.bbox.join(", ")}]</span>` : ""}
        </div>
        <div class="evidence-preview">${imageHtml}</div>
      </div>
    `;
    })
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
