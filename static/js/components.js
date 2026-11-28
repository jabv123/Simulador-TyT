import { iconLabel } from "./icons.js";

export function renderTable(headers, rows, { searchable = true } = {}) {
  if (!rows.length) return '<div class="empty">No hay registros para mostrar.</div>';
  const search = searchable
    ? '<label class="table-search">Buscar en esta tabla<input type="search" data-table-search placeholder="Escribe para filtrar resultados"></label>'
    : "";
  const headersText = headers.join(" ");
  const taggedRows = rows.map((row) => {
    const plainText = row.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
    return row.replace(
      "<tr>",
      `<tr data-table-row data-table-search-text="${escapeHtml(`${headersText} ${plainText}`)}">`
    );
  });
  return `${search}<div class="table-wrap"><table><thead><tr>${headers.map((item) => `<th>${escapeHtml(item)}</th>`).join("")}</tr></thead><tbody>${taggedRows.join("")}</tbody></table></div>`;
}

export function renderPagination({ page, hasPrevious, hasNext, previousId, nextId }) {
  return `<div class="toolbar pagination">
    <button class="action-icon-btn" type="button" id="${escapeHtml(previousId)}" ${hasPrevious ? "" : "disabled"}>${iconLabel("prev", "Anterior")}</button>
    <span>Página ${page}</span>
    <button class="action-icon-btn" type="button" id="${escapeHtml(nextId)}" ${hasNext ? "" : "disabled"}>${iconLabel("next", "Siguiente")}</button>
  </div>`;
}

export function showToast(message, kind = "success") {
  const region = document.querySelector("#toast-region");
  if (!region) return;
  const toast = document.createElement("div");
  toast.className = `toast toast-${kind}`;
  toast.setAttribute("role", kind === "error" ? "alert" : "status");
  toast.textContent = message;
  region.append(toast);
  window.setTimeout(() => toast.remove(), 4200);
}

const EYE_OPEN_ICON = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>';
const EYE_CLOSED_ICON = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c6.5 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68"/><path d="M6.61 6.61A13.53 13.53 0 0 0 2 12s3.5 7 10 7a9.74 9.74 0 0 0 5.39-1.61"/><line x1="2" y1="2" x2="22" y2="22"/><path d="M9.88 9.88a3 3 0 1 0 4.24 4.24"/></svg>';

function setPasswordVisibility(input, toggle, visible) {
  input.type = visible ? "text" : "password";
  toggle.innerHTML = visible ? EYE_CLOSED_ICON : EYE_OPEN_ICON;
  toggle.setAttribute("aria-label", visible ? "Ocultar contraseña" : "Mostrar contraseña");
  toggle.setAttribute("title", visible ? "Ocultar contraseña" : "Mostrar contraseña");
  toggle.setAttribute("aria-pressed", String(visible));
}

export function enhancePasswordInputs(root = document) {
  if (!root || typeof root.querySelectorAll !== "function") return;
  root.querySelectorAll('input[type="password"]:not([data-password-enhanced])').forEach((input) => {
    input.dataset.passwordEnhanced = "true";
    const wrapper = document.createElement("span");
    wrapper.className = "password-field";
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "password-toggle";
    toggle.dataset.passwordToggle = "";
    setPasswordVisibility(input, toggle, false);
    input.parentNode.insertBefore(wrapper, input);
    wrapper.append(input, toggle);
  });
}

export function openModal({ title, content, onClose } = {}) {
  const dialog = document.createElement("dialog");
  dialog.className = "app-modal";
  const heading = document.createElement("div");
  heading.className = "modal-header";
  const headingTitle = document.createElement("h2");
  headingTitle.textContent = title || "Información";
  const closeButton = document.createElement("button");
  closeButton.type = "button";
  closeButton.className = "action-icon-btn";
  closeButton.dataset.modalClose = "";
  closeButton.setAttribute("aria-label", "Cerrar");
  closeButton.innerHTML = iconLabel("cancel", "Cerrar");
  heading.append(headingTitle, closeButton);
  const modalContent = document.createElement("div");
  modalContent.className = "modal-content";
  dialog.append(heading, modalContent);
  modalContent.append(
    content instanceof Node ? content : document.createTextNode(String(content || ""))
  );
  enhancePasswordInputs(modalContent);
  const close = () => {
    dialog.close();
    dialog.remove();
    onClose?.();
  };
  closeButton.addEventListener("click", close);
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) close();
  });
  dialog.addEventListener("close", () => dialog.remove(), { once: true });
  document.body.append(dialog);
  dialog.showModal();
  return { dialog, close };
}

export function initializeFormValidation(root = document) {
  enhancePasswordInputs(root);
  root.addEventListener("click", (event) => {
    const toggle = event.target instanceof Element
      ? event.target.closest("[data-password-toggle]")
      : null;
    if (!toggle) return;
    const input = toggle.closest(".password-field")?.querySelector("input");
    if (!input) return;
    setPasswordVisibility(input, toggle, input.type === "password");
  });
  root.addEventListener("reset", (event) => {
    if (!(event.target instanceof HTMLFormElement)) return;
    event.target.querySelectorAll(".password-field").forEach((field) => {
      const input = field.querySelector("input");
      const toggle = field.querySelector("[data-password-toggle]");
      if (input && toggle) setPasswordVisibility(input, toggle, false);
    });
  }, true);
  root.addEventListener("invalid", (event) => {
    event.target.classList.add("is-invalid");
  }, true);
  root.addEventListener("input", (event) => {
    if (event.target instanceof HTMLInputElement
      && event.target.matches("[data-table-search]")) {
      const table = event.target.closest(".table-search").nextElementSibling;
      const term = event.target.value.trim().toLocaleLowerCase();
      table.querySelectorAll("[data-table-row]").forEach((row) => {
        const rowSearchText = (row.dataset.tableSearchText || row.textContent || "").toLocaleLowerCase();
        const selectedHistoryFilter = table.dataset.historyFilter || "all";
        const matchesHistoryFilter = selectedHistoryFilter === "all"
          || (row.dataset.historyKinds || "all")
            .split(" ")
            .includes(selectedHistoryFilter);
        row.hidden = !matchesHistoryFilter || !rowSearchText.includes(term);
      });
      return;
    }
    if (event.target instanceof HTMLInputElement
      || event.target instanceof HTMLSelectElement
      || event.target instanceof HTMLTextAreaElement) {
      event.target.classList.toggle("is-invalid", !event.target.checkValidity());
    }
  });
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}
