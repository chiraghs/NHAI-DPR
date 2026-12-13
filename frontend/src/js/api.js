import { API_BASE } from "./config.js";

export async function fetchObservations() {
  const res = await fetch(`${API_BASE}/observations`, { signal: AbortSignal.timeout(2500) });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function submitReviewAction(obsId, status, comment = "") {
  const res = await fetch(`${API_BASE}/observations/${obsId}/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status, comment }),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function uploadDprFiles(projectId, files) {
  const formData = new FormData();
  formData.append("project_id", projectId);
  for (const file of files) {
    formData.append("files", file);
  }
  const res = await fetch(`${API_BASE}/documents/upload`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchCapabilities() {
  const res = await fetch(`${API_BASE}/capabilities`, { signal: AbortSignal.timeout(2000) });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchDocuments() {
  const res = await fetch(`${API_BASE}/documents`, { signal: AbortSignal.timeout(2500) });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export function getEvidenceImageUrl(docId, page, bbox) {
  const base = `${API_BASE}/documents/${encodeURIComponent(docId)}/pages/${encodeURIComponent(page)}/image`;
  if (Array.isArray(bbox) && bbox.length === 4) {
    return `${base}?bbox=${bbox.join(",")}`;
  }
  return base;
}

export function getExportUrl(fmt) {
  return `${API_BASE}/export/${fmt}`;
}
