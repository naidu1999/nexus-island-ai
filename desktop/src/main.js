const { app, BrowserWindow, globalShortcut, ipcMain, screen, Tray, Menu, nativeImage, shell, dialog } = require("electron");
const { spawn } = require("child_process");
const path = require("path");
const fs = require("fs");
const os = require("os");

// ---------- Single instance ----------
if (!app.requestSingleInstanceLock()) app.exit(0);

const DATA_DIR = path.join(app.getPath("userData"));
const SETTINGS_FILE = path.join(DATA_DIR, "settings.json");
const PERMS_FILE = path.join(DATA_DIR, "permissions.json");
const AUDIT_FILE = path.join(DATA_DIR, "audit.log");

const DEFAULT_SETTINGS = {
  mode: "island-only", // fully-enabled | island-only | fully-disabled
  theme: "dark",
  backendUrl: "http://127.0.0.1:8765",
  aiProvider: "openai", // openai | ollama | gemini
  aiModel: "gpt-4o-mini",
  globalShortcut: "CommandOrControl+Shift+F12",
  showOnStartup: true,
  startWithWindows: false,
  activeWindowCapture: true,
  wholeScreenCapture: false,
};

const PERMISSIONS = [
  "screen-capture",
  "microphone",
  "camera",
  "mouse-keyboard",
  "browser-sessions",
  "local-files",
  "clipboard",
  "applications",
  "terminal-powershell",
  "network-resources",
];

const DEFAULT_PERMS = Object.fromEntries(PERMISSIONS.map((p) => [p, false]));

function readJson(file, fallback) {
  try { return JSON.parse(fs.readFileSync(file, "utf8")); } catch { return fallback; }
}
function writeJson(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(data, null, 2));
}

let settings = { ...DEFAULT_SETTINGS, ...readJson(SETTINGS_FILE, {}) };
let permissions = { ...DEFAULT_PERMS, ...readJson(PERMS_FILE, {}) };
app.isQuitting = false;

function saveSettings() { writeJson(SETTINGS_FILE, settings); }

function applyStartup() {
  try {
    app.setLoginItemSettings({
      openAtLogin: !!settings.startWithWindows,
      path: process.execPath,
      args: [],
    });
  } catch (e) { /* ignore */ }
}
function savePerms() { writeJson(PERMS_FILE, permissions); }

function audit(action, permission, status, result) {
  const line = JSON.stringify({ time: new Date().toISOString(), action, permission, status, result }) + "\n";
  try { fs.appendFileSync(AUDIT_FILE, line); } catch {}
}

// ---------- State ----------
let win = null;
let tray = null;
let backendProc = null;
let expanded = false;
let emergencyActive = false;
let taskRunning = false;
let paused = false;

const ISLAND_W = 360;
const ISLAND_H_COLLAPSED = 44;
const ISLAND_H_EXPANDED = 420;

function createWindow() {
  const { width } = screen.getPrimaryDisplay().workAreaSize;
  win = new BrowserWindow({
    width: ISLAND_W,
    height: ISLAND_H_COLLAPSED,
    x: Math.round((width - ISLAND_W) / 2),
    y: 12,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    hasShadow: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });
  win.loadFile(path.join(__dirname, "..", "renderer", "index.html"));
  win.on("blur", () => {
    if (expanded) {
      expanded = false;
      resizeIsland(false);
      win.webContents.send("island:state", { expanded: false });
    }
  });
  win.on("close", (e) => {
    if (!app.isQuitting) {
      e.preventDefault();
      win.hide();
    }
  });
}

function resizeIsland(exp) {
  if (!win) return;
  const { width } = screen.getPrimaryDisplay().workAreaSize;
  const h = exp ? ISLAND_H_EXPANDED : ISLAND_H_COLLAPSED;
  const x = Math.round((width - ISLAND_W) / 2);
  win.setBounds({ x, y: 12, width: ISLAND_W, height: h });
}

function broadcastMode() {
  if (win) win.webContents.send("mode:changed", settings.mode);
}

// ---------- Backend process ----------
function startBackend() {
  if (settings.mode === "fully-disabled") return;
  if (backendProc) return;
  const backendDir = path.join(__dirname, "..", "..", "backend");
  const python = process.platform === "win32" ? "python" : "python3";
  backendProc = spawn(python, ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8765"], {
    cwd: backendDir,
    stdio: ["ignore", "pipe", "pipe"],
    detached: false,
  });
  backendProc.stdout.on("data", (d) => process.stdout.write("[backend] " + d));
  backendProc.stderr.on("data", (d) => process.stderr.write("[backend] " + d));
  backendProc.on("exit", () => { backendProc = null; });
}

function stopBackend() {
  if (backendProc) {
    try { backendProc.kill(); } catch {}
    backendProc = null;
  }
}

// ---------- Tray ----------
function createTray() {
  const img = nativeImage.createEmpty();
  tray = new Tray(img);
  tray.setToolTip("Nexus Island AI");
  const menu = Menu.buildFromTemplate([
    { label: "Show Dynamic Island", click: () => { if (win) { win.show(); win.focus(); win.webContents.send("island:show"); } } },
    { label: "Hide Dynamic Island", click: () => { if (win) { win.hide(); } } },
    { label: "Open AI Assistant", click: () => { if (win) { win.show(); win.focus(); expanded = true; resizeIsland(true); win.webContents.send("island:state", { expanded: true }); } } },
    { type: "separator" },
    { label: "Pause Agent", click: () => { paused = true; audit("task-pause", null, "ok", null); if (win) win.webContents.send("activity", { type: "paused" }); } },
    { label: "Resume Agent", click: () => { paused = false; emergencyActive = false; audit("task-resume", null, "ok", null); } },
    { label: "Disable AI", click: () => setMode("island-only") },
    { label: "Enable AI", click: () => setMode("fully-enabled") },
    { type: "separator" },
    { label: "Mode: Fully Enabled", type: "radio", checked: settings.mode === "fully-enabled", click: () => setMode("fully-enabled") },
    { label: "Mode: Island Only", type: "radio", checked: settings.mode === "island-only", click: () => setMode("island-only") },
    { label: "Mode: Fully Disabled", type: "radio", checked: settings.mode === "fully-disabled", click: () => setMode("fully-disabled") },
    { type: "separator" },
    { label: "Emergency Stop", click: () => triggerEmergency() },
    { type: "separator" },
    { label: "Settings", click: () => openSettingsWindow() },
    { label: "Start with Windows", type: "checkbox", checked: !!settings.startWithWindows, click: (item) => { settings.startWithWindows = item.checked; saveSettings(); applyStartup(); } },
    { type: "separator" },
    { label: "Exit Application", click: () => { app.isQuitting = true; app.quit(); } },
  ]);
  tray.setContextMenu(menu);
}

function setMode(mode) {
  settings.mode = mode;
  saveSettings();
  if (mode === "fully-disabled") {
    stopBackend();
    triggerEmergency();
  } else if (mode === "island-only") {
    stopBackend();
  } else {
    startBackend();
  }
  broadcastMode();
  audit("mode-change", null, "ok", mode);
}

function triggerEmergency() {
  emergencyActive = true;
  taskRunning = false;
  paused = false;
  stopBackend();
  if (win) win.webContents.send("emergency:triggered", { time: new Date().toISOString() });
  audit("emergency-stop", null, "ok", "triggered");
  // Flag stays set until user explicitly resumes.
}

// ---------- Settings window ----------
let settingsWin = null;
function openSettingsWindow() {
  if (settingsWin) { settingsWin.focus(); return; }
  settingsWin = new BrowserWindow({
    width: 720, height: 600,
    title: "Nexus Island AI - Settings",
    webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, nodeIntegration: false },
  });
  settingsWin.loadFile(path.join(__dirname, "..", "renderer", "settings.html"));
  settingsWin.on("closed", () => { settingsWin = null; });
}

// ---------- IPC ----------
ipcMain.handle("mode:get", () => settings.mode);
ipcMain.handle("mode:set", (_, mode) => { setMode(mode); return settings.mode; });

ipcMain.handle("permissions:list", () => ({ ...permissions }));
ipcMain.handle("permissions:set", (_, id, value) => {
  if (!PERMISSIONS.includes(id)) return { ok: false, error: "unknown permission" };
  permissions[id] = !!value;
  savePerms();
  audit("permission-change", id, value ? "granted" : "revoked", null);
  if (win) win.webContents.send("permissions:changed", { ...permissions });
  return { ok: true };
});

ipcMain.handle("settings:get", () => ({ ...settings }));
ipcMain.handle("settings:set", (_, patch) => {
  Object.assign(settings, patch || {});
  saveSettings();
  if (patch && Object.prototype.hasOwnProperty.call(patch, "startWithWindows")) {
    applyStartup();
  }
  return { ...settings };
});

ipcMain.on("island:toggle-expand", () => {
  expanded = !expanded;
  resizeIsland(expanded);
  if (win) win.webContents.send("island:state", { expanded });
});
ipcMain.on("island:collapse", () => {
  expanded = false;
  resizeIsland(false);
  if (win) win.webContents.send("island:state", { expanded: false });
});
ipcMain.on("island:hide", () => { if (win) win.hide(); });
ipcMain.on("island:show", () => { if (win) { win.show(); win.focus(); } });
ipcMain.on("settings:open", () => openSettingsWindow());
ipcMain.on("dashboard:open", () => openSettingsWindow());

ipcMain.on("emergency:stop", () => triggerEmergency());
ipcMain.on("task:pause", () => { paused = true; audit("task-pause", null, "ok", null); if (win) win.webContents.send("activity", { type: "paused" }); });
ipcMain.on("task:resume", () => { paused = false; emergencyActive = false; audit("task-resume", null, "ok", null); });
ipcMain.on("task:stop", () => { taskRunning = false; paused = false; audit("task-stop", null, "ok", null); });
ipcMain.on("control:disable", () => setMode("island-only"));
ipcMain.on("app:exit", () => app.quit());

// Chat: proxy to backend
ipcMain.handle("chat:send", async (_, text) => {
  if (emergencyActive) return { ok: false, error: "Emergency stop active. Resume first." };
  if (settings.mode === "fully-disabled") return { ok: false, error: "App disabled." };
  audit("chat", null, "started", text.slice(0, 80));
  try {
    const res = await fetch(`${settings.backendUrl}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, provider: settings.aiProvider, model: settings.aiModel }),
    });
    const data = await res.json();
    audit("chat", null, "done", null);
    return { ok: true, ...data };
  } catch (e) {
    audit("chat", null, "error", String(e));
    return { ok: false, error: String(e) };
  }
});

// ---------- App lifecycle ----------
app.whenReady().then(() => {
  createWindow();
  createTray();
  applyStartup();
  if (settings.showOnStartup) { win.show(); }
  if (settings.mode === "fully-enabled") startBackend();
  // global shortcut
  try {
    globalShortcut.register(settings.globalShortcut, () => {
      if (win) {
        if (win.isVisible()) win.hide(); else { win.show(); win.focus(); }
      }
    });
  } catch {}
});

app.on("second-instance", () => {
  if (win) { win.show(); win.focus(); }
});

app.on("window-all-closed", () => { /* keep running in tray */ });

app.on("before-quit", () => {
  app.isQuitting = true;
  stopBackend();
  globalShortcut.unregisterAll();
});

// helper for renderer
function openSettingsWindow() { /* defined above */ }
