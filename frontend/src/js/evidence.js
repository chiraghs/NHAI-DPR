export function renderEvidencePanel(panel, obs) {
  if (!panel || !obs) return;

  const cards = (obs.evidence || [])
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
