if (!Object.hasOwn(HTMLElement.prototype, "popover")) {
  import("https://unpkg.com/@oddbird/popover-polyfill@latest/dist/popover.min.js");
}

const API_BASE = "http://localhost:8000/api/v1";

function setupResponsiveNav() {
  const header = document.querySelector(".site-header");
  const inner = header?.querySelector(".header-inner");
  const menu = document.getElementById("site-menu");
  if (!header || !inner || !menu) return;

  let lastCollapsedWidth = 0;

  const measure = () => {
    const isWide = header.classList.contains("is-wide");
    if (!isWide && header.clientWidth <= lastCollapsedWidth) {
      return;
    }

    const wasOpen = !isWide && menu.matches(":popover-open");
    header.classList.add("is-measuring", "is-wide");
    menu.removeAttribute("popover");

    const fits = inner.scrollWidth <= inner.clientWidth;

    if (fits) {
      header.classList.add("is-wide");
    } else {
      header.classList.remove("is-wide");
      menu.setAttribute("popover", "auto");
      lastCollapsedWidth = header.clientWidth;
      if (wasOpen) {
        menu.showPopover();
      }
    }

    requestAnimationFrame(() => {
      header.classList.remove("is-measuring");
    });
  };

  const observer = new ResizeObserver(measure);
  observer.observe(header);
  observer.observe(menu);
  measure();
}

function setupTableFilter() {
  const input = document.getElementById("dpr-search");
  const tbody = document.getElementById("dpr-table-body");
  if (!input || !tbody) return;

  input.addEventListener("input", () => {
    const query = input.value.trim().toLowerCase();
    for (const row of tbody.rows) {
      const text = row.textContent?.toLowerCase() ?? "";
      row.hidden = query !== "" && !text.includes(query);
    }
  });
}

async function checkBackendHealth() {
  const statusEl = document.getElementById("api-status");
  if (!statusEl) return;

  try {
    const response = await fetch(`${API_BASE}/health`, { signal: AbortSignal.timeout(2000) });
    if (!response.ok) throw new Error("Non-OK response");
    const data = await response.json();
    if (data.status === "ok") {
      statusEl.textContent = "Connected";
      statusEl.className = "badge ok";
      return;
    }
  } catch {
    statusEl.textContent = "Offline (Static Preview)";
    statusEl.className = "badge neutral";
  }
}

setupResponsiveNav();
setupTableFilter();
checkBackendHealth();
