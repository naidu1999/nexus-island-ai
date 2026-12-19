const { contextBridge, ipcRenderer } = require("electron");

const on = (ch) => (fn) => ipcRenderer.on(ch, (_, d) => fn(d));

contextBridge.exposeInMainWorld("nexus", {
  // Window / island
  toggleExpand: () => ipcRenderer.send("island:toggle-expand"),
  collapse: () => ipcRenderer.send("island:collapse"),
  openSettings: () => ipcRenderer.send("settings:open"),
  openDashboard: () => ipcRenderer.send("dashboard:open"),
  onIslandState: on("island:state"),

  // Modes
  setMode: (mode) => ipcRenderer.invoke("mode:set", mode),
  getMode: () => ipcRenderer.invoke("mode:get"),
  onMode: on("mode:changed"),

  // Permissions
  permissionsList: () => ipcRenderer.invoke("permissions:list"),
  permissionSet: (id, value) => ipcRenderer.invoke("permissions:set", id, value),
  onPermissions: on("permissions:changed"),

  // Emergency stop / pause
  emergencyStop: () => ipcRenderer.send("emergency:stop"),
  pauseTask: () => ipcRenderer.send("task:pause"),
  resumeTask: () => ipcRenderer.send("task:resume"),
  stopTask: () => ipcRenderer.send("task:stop"),
  disableControl: () => ipcRenderer.send("control:disable"),
  hideIsland: () => ipcRenderer.send("island:hide"),
  showIsland: () => ipcRenderer.send("island:show"),
  exitApp: () => ipcRenderer.send("app:exit"),
  onEmergency: on("emergency:triggered"),

  // Chat / agent
  sendChat: (text) => ipcRenderer.invoke("chat:send", text),
  onChatDelta: on("chat:delta"),
  onChatDone: on("chat:done"),
  onTaskProgress: on("task:progress"),
  onActivity: on("activity"),

  // Settings
  settingsGet: () => ipcRenderer.invoke("settings:get"),
  settingsSet: (patch) => ipcRenderer.invoke("settings:set", patch),

  // Tray / global shortcut handled in main
});
