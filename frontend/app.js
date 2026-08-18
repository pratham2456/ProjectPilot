const API = "/api";

// ---- Navigation ----
document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    document.querySelectorAll(".view").forEach((v) => v.classList.add("hidden"));
    document.getElementById(`view-${btn.dataset.view}`).classList.remove("hidden");
    if (btn.dataset.view === "dashboard") loadDashboard();
    if (btn.dataset.view === "memory") loadMemories();
  });
});

function typeTag(type) {
  return `<span class="tag ${type}">${type}</span>`;
}

function memoryCard(m, showSimilarity) {
  const sim = showSimilarity && m.similarity != null
    ? `<span class="sim-badge">${Math.round(m.similarity * 100)}% match</span>` : "";
  return `
    <div class="memory-card">
      <div class="top">${typeTag(m.type)} ${sim}</div>
      <div class="title">${escapeHtml(m.title)}</div>
      <div class="desc">${escapeHtml(m.description)}</div>
      ${m.outcome ? `<div class="desc"><strong>Outcome:</strong> ${escapeHtml(m.outcome)}</div>` : ""}
      <div class="meta"><span>${new Date(m.created_at).toLocaleDateString()}</span></div>
    </div>`;
}

function escapeHtml(s) {
  const d = document.createElement("div");
  d.innerText = s ?? "";
  return d.innerHTML;
}

// ---- Dashboard ----
async function loadDashboard() {
  const res = await fetch(`${API}/dashboard`);
  const data = await res.json();
  const counts = data.counts || {};
  const stats = [
    ["TOTAL", "Total Memories"], ["INCIDENT", "Incidents"], ["DECISION", "Decisions"],
    ["SOLUTION", "Solutions"], ["LESSON", "Lessons"],
  ];
  document.getElementById("stat-grid").innerHTML = stats.map(
    ([key, label]) => `<div class="stat-card"><div class="n">${counts[key] || 0}</div><div class="l">${label}</div></div>`
  ).join("");
  document.getElementById("recent-list").innerHTML =
    (data.recent || []).map((m) => memoryCard(m, false)).join("") || `<div class="trace-empty">No memories yet.</div>`;
}

// ---- Memory page ----
async function loadMemories() {
  const res = await fetch(`${API}/memories`);
  const data = await res.json();
  document.getElementById("memory-table").innerHTML =
    data.map((m) => memoryCard(m, false)).join("") || `<div class="trace-empty">No memories saved yet.</div>`;
}

// ---- Add memory modal ----
const modal = document.getElementById("add-memory-modal");
document.getElementById("open-add-memory").addEventListener("click", () => modal.classList.remove("hidden"));
document.getElementById("cancel-add-memory").addEventListener("click", () => modal.classList.add("hidden"));
document.getElementById("add-memory-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  const payload = Object.fromEntries(f.entries());
  await fetch(`${API}/memories`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
  });
  modal.classList.add("hidden");
  e.target.reset();
  loadMemories();
  loadDashboard();
});

// ---- Agent chat ----
const chatWindow = document.getElementById("chat-window");
const traceList = document.getElementById("trace-list");
const usedMemories = document.getElementById("used-memories");

document.getElementById("chat-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("chat-input");
  const message = input.value.trim();
  if (!message) return;
  appendChat("user", message);
  input.value = "";
  traceList.innerHTML = `<div class="trace-empty">Working...</div>`;
  usedMemories.innerHTML = "";

  const res = await fetch(`${API}/chat`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message }),
  });
  if (!res.ok) {
    appendChat("assistant", "Something went wrong talking to the agent.");
    return;
  }
  const data = await res.json();
  appendChat("assistant", data.answer);
  traceList.innerHTML = data.trace.map(
    (s) => `<div class="trace-step">${escapeHtml(s.label)}${s.detail ? `<div class="detail">${escapeHtml(s.detail)}</div>` : ""}</div>`
  ).join("");
  usedMemories.innerHTML = data.used_memories.length
    ? data.used_memories.map((m) => memoryCard(m, true)).join("")
    : `<div class="trace-empty">No project memory was used for this answer.</div>`;
});

function appendChat(role, text) {
  const div = document.createElement("div");
  div.className = `chat-msg ${role}`;
  div.innerText = text;
  chatWindow.appendChild(div);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

// ---- Search ----
document.getElementById("search-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const query = document.getElementById("search-input").value.trim();
  if (!query) return;
  const res = await fetch(`${API}/memories/search`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ query }),
  });
  const data = await res.json();
  document.getElementById("search-results").innerHTML =
    data.map((m) => memoryCard(m, true)).join("") || `<div class="trace-empty">No similar memories found.</div>`;
});

// initial load
loadDashboard();
