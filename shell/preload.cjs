// preload.cjs — most mezi hrou a obalem: window.mortalShell { quit(), platform, electron }.
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('mortalShell', {
  quit: () => ipcRenderer.send('mortal:quit'),
  platform: process.platform,
  electron: process.versions.electron,
});
