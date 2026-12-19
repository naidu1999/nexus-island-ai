const $ = (id) => document.getElementById(id);

function timeStr() {
  const d = new Date();
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
function updateTime() { $("#timeLabel").textContent = timeStr(); }
setInterval(updateTime, 1000); updateTime();

const island = $("#island");
const panel = $("#panel");
let expanded = false;

function setExpanded(v) {
  expanded = v;
  island.classList.toggle("collapsed", !v);
  panel.classList.toggle("hidden", !v);
}
// toggle on pill click
$("#pill").addEventListener("click", (e) => {
  if (e.target.closest("button")) return;
  if (window.nexus) window.nexus.toggleExpand();
});
window.nexus.onIslandState((s) => {
  expanded = !!s.expanded;
  panel.classList.toggle("hidden", !expanded);
});

// Chat
function appendMsg(role, text) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = (role === "user" ? "You: " : "AI: ") + text;
  $("#chatLog").appendChild(div);
  $("#chatLog").scrollTop = $("#chatLog").scrollHeight;
}
$("#sendBtn").addEventListener("click", async () => {
  const text = $("#chatInput").value.trim();
  if (!text) return;
  $("#chatInput").value = "";
  appendMsg("user", text);
  const r = await window.nexus.sendChat(text);
  if (r && r.ok) appendMsg("assistant", r.reply || JSON.stringify(r));
  else appendMsg("assistant", "Error: " + (r && r.error ? r.error : "unknown"));
});

// Activity
window.nexus.onActivity((a) => { $("#activityLabel").textContent = a.type || "active"; });

// Mode badge
window.nexus.onMode((m) => { $("#modeBadge").textContent = m.replace("-", " "); });

// Emergency
$("#stopBtn").addEventListener("click", () => window.nexus.emergencyStop());
window.nexus.onEmergency(() => { $("#activityLabel").textContent = "EMERGENCY STOP"; });

// Controls
$("#pauseBtn").addEventListener("click", () => window.nexus.pauseTask());
$("#resumeBtn").addEventListener("click", () => window.nexus.resumeTask());
$("#disableBtn").addEventListener("click", () => window.nexus.disableControl());
$("#settingsBtn").addEventListener("click", () => window.nexus.openSettings());

// Permissions render
async function renderPerms() {
  const p = await window.nexus.permissionsList();
  const box = $("#perms");
  box.innerHTML = "";
  for (const k of Object.keys(p)) {
    const label = document.createElement("label");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = !!p[k];
    cb.addEventListener("change", () => window.nexus.permissionSet(k, cb.checked));
    label.appendChild(cb);
    label.append(" " + k);
    box.appendChild(label);
  }
}
renderPerms();
window.nexus.onPermissions(renderPerms);

// Settings load
(async () => {
  const s = await window.nexus.settingsGet();
  $("#modeBadge").textContent = (s.mode || "").replace("-", " ");
})();
