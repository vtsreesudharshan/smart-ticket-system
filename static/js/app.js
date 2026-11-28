// Dashboard logic: talks to the REST API with fetch(), renders with safe DOM/escaped strings.
const $ = (sel) => document.querySelector(sel);
const api = {
  async call(url, opts = {}) {
    const res = await fetch(url, { headers: { "Content-Type": "application/json" }, ...opts });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw Object.assign(new Error(data.error || "Request failed"), { details: data.details });
    return data;
  },
  list: (q) => api.call("/api/tickets" + q),
  stats: () => api.call("/api/stats"),
  create: (body) => api.call("/api/tickets", { method: "POST", body: JSON.stringify(body) }),
  update: (id, body) => api.call(`/api/tickets/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  remove: (id) => api.call(`/api/tickets/${id}`, { method: "DELETE" }),
};

// Escape user-supplied text before putting it in innerHTML (prevents XSS).
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function toast(msg, isError = false) {
  const el = $("#toast");
  el.className = `toast align-items-center border-0 text-bg-${isError ? "danger" : "dark"}`;
  $("#toast-msg").textContent = msg;
  bootstrap.Toast.getOrCreateInstance(el, { delay: 3500 }).show();
}

async function loadStats() {
  const s = await api.stats();
  $("#stat-total").textContent = s.total;
  $("#stat-open").textContent = s.open;
  $("#stat-resolved").textContent = s.resolved;
  $("#stat-high").textContent = s.high_priority;
  const max = Math.max(1, ...Object.values(s.by_category));
  $("#category-bars").innerHTML = Object.entries(s.by_category).map(([name, n]) => `
    <div class="bar-row"><span>${esc(name)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${(n / max) * 100}%"></div></div>
      <strong class="text-end">${n}</strong></div>`).join("");
}

function currentQuery() {
  const p = new URLSearchParams();
  if ($("#filter-category").value) p.set("category", $("#filter-category").value);
  if ($("#filter-priority").value) p.set("priority", $("#filter-priority").value);
  const q = p.toString();
  return q ? "?" + q : "";
}

async function loadTickets() {
  const tickets = await api.list(currentQuery());
  $("#empty-state").classList.toggle("d-none", tickets.length > 0);
  $("#ticket-table").classList.toggle("d-none", tickets.length === 0);
  $("#ticket-body").innerHTML = tickets.map((t) => `
    <tr data-id="${t.id}">
      <td class="text-muted">${t.id}</td>
      <td><div class="ticket-title">${esc(t.title)}</div>
          <div class="ticket-desc" title="${esc(t.description)}">${esc(t.description)}</div>
          <div class="ticket-meta">${esc(t.customer_name)} · ${esc(t.created_at)}</div></td>
      <td><span class="cat-tag">${esc(t.category)}</span><div class="conf">${Math.round((t.category_conf || 0) * 100)}% sure</div></td>
      <td><span class="badge-pill p-${esc(t.priority)}">${esc(t.priority)}</span></td>
      <td><select class="form-select form-select-sm status-select" aria-label="Status for ticket ${t.id}">
          ${window.STATUSES.map((s) => `<option ${s === t.status ? "selected" : ""}>${s}</option>`).join("")}</select></td>
      <td><button class="btn btn-sm btn-outline-danger btn-del" aria-label="Delete ticket ${t.id}">Delete</button></td>
    </tr>`).join("");
}

const refresh = () => Promise.all([loadTickets(), loadStats()]).catch((e) => toast(e.message, true));

// ---- form submit ----
const form = $("#ticket-form");
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  form.querySelectorAll(".is-invalid").forEach((el) => el.classList.remove("is-invalid"));
  const body = Object.fromEntries(new FormData(form));
  const btn = $("#submit-btn");
  btn.disabled = true; btn.textContent = "Submitting…";
  try {
    const t = await api.create(body);
    form.reset();
    toast(`Ticket #${t.id} filed as ${t.category} · ${t.priority} priority`);
    await refresh();
  } catch (err) {
    if (err.details) {
      for (const [field, msg] of Object.entries(err.details)) {
        const input = form.elements[field];
        if (input) { input.classList.add("is-invalid"); input.nextElementSibling.textContent = msg; }
      }
      toast("Fix the highlighted fields and submit again.", true);
    } else toast(err.message, true);
  } finally { btn.disabled = false; btn.textContent = "Submit ticket"; }
});

// ---- table actions (event delegation) ----
$("#ticket-body").addEventListener("change", async (e) => {
  if (!e.target.classList.contains("status-select")) return;
  const id = e.target.closest("tr").dataset.id;
  try { await api.update(id, { status: e.target.value }); toast(`Ticket #${id} marked ${e.target.value}`); loadStats(); }
  catch (err) { toast(err.message, true); refresh(); }
});
$("#ticket-body").addEventListener("click", async (e) => {
  if (!e.target.classList.contains("btn-del")) return;
  const id = e.target.closest("tr").dataset.id;
  if (!confirm(`Delete ticket #${id}? This cannot be undone.`)) return;
  try { await api.remove(id); toast(`Ticket #${id} deleted`); refresh(); } catch (err) { toast(err.message, true); }
});

// ---- filters ----
["#filter-category", "#filter-priority"].forEach((s) => $(s).addEventListener("change", loadTickets));
$("#clear-filters").addEventListener("click", () => { $("#filter-category").value = ""; $("#filter-priority").value = ""; loadTickets(); });

refresh();
