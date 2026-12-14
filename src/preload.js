const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('tommyAPI', {
  setIslandMode: (mode) => ipcRenderer.invoke('set-island-mode', mode),
  getSystemStats: () => ipcRenderer.invoke('get-system-stats'),
  launchApp: (appName) => ipcRenderer.invoke('launch-app', appName),
  systemAction: (action) => ipcRenderer.invoke('system-action', action),
  cleanStorage: () => ipcRenderer.invoke('system-action', 'clean-storage'),
  openUrl: (url) => ipcRenderer.invoke('open-url', url),
  getSettings: () => ipcRenderer.invoke('get-settings'),
  saveSettings: (settings) => ipcRenderer.invoke('save-settings', settings),
  minimizeIsland: () => ipcRenderer.invoke('minimize-island'),
  transcribeAudio: (audio, mimeType, apiKey) => ipcRenderer.invoke('transcribe-audio', { audio, mimeType, apiKey }),
  quitApp: () => ipcRenderer.invoke('quit-app'),
  onToggleShortcut: (callback) => {
    ipcRenderer.on('toggle-island-shortcut', () => callback());
  }
});
