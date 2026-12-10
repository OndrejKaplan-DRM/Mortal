// main.cjs — přenosný obal MORTAL (Electron 45): celá obrazovka bez okna (kiosk), hra z dist/ přes protokol
// app://, window.mortalShell.quit() pro menu. Režim --smoke=<soubor.png> pro CI: spustí demo zápas, uloží snímek
// obrazovky a log konzole (<soubor>.json) a skončí (kód 1 při chybě v konzoli). --windowed = okno pro ladění.
const { app, BrowserWindow, ipcMain, net, protocol } = require('electron');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);

const GAME = path.resolve(app.isPackaged ? path.join(process.resourcesPath, 'game') : path.join(__dirname, '..', 'dist'));
const arg = (name) => {
  const a = process.argv.find((x) => x === `--${name}` || x.startsWith(`--${name}=`));
  return a ? (a.includes('=') ? a.slice(a.indexOf('=') + 1) : true) : null;
};
const smoke = arg('smoke');
const windowed = !!arg('windowed') || !!smoke;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
app.commandLine.appendSwitch('disable-renderer-backgrounding');
app.commandLine.appendSwitch('ignore-gpu-blocklist'); // starší ovladače (HD 520) mívají WebGL2 na černé listině
if (smoke || arg('software')) { // CI bez GPU: softwarové WebGL
  app.commandLine.appendSwitch('use-angle', 'swiftshader');
  app.commandLine.appendSwitch('enable-unsafe-swiftshader');
}

function serveGame() {
  protocol.handle('app', (req) => {
    let rel = decodeURIComponent(new URL(req.url).pathname);
    if (rel === '/' || rel === '') rel = '/index.html';
    const file = path.normalize(path.join(GAME, rel));
    if (!file.startsWith(GAME)) return new Response('forbidden', { status: 403 });
    return net.fetch(pathToFileURL(file).toString());
  });
}

async function runSmoke(win, logs) {
  const out = path.resolve(String(smoke));
  await wait(6000);
  const info = await win.webContents.executeJavaScript(`(() => { const a = window.__mortal.app;
    a.go('fight', { p1: a.roster[0], p2: a.roster[1], mode: 'demo', arena: a.arenaIds[0] });
    return { arenas: a.arenaIds, roster: a.roster, shell: !!window.mortalShell }; })()`);
  await wait(7000);
  const img = await win.webContents.capturePage();
  fs.writeFileSync(out, img.toPNG());
  const st = await win.webContents.executeJavaScript(`(() => { const m = window.__mortal; const g = m.game;
    return { tick: g.tick, phase: g.phase, hp: g.fighters.map((f) => f.hp), fps: Math.round(m.app.stats?.fps || 0),
      p95: m.app.stats?.p95, draws: m.app.renderer.drawCalls }; })()`);
  const errors = logs.filter((l) => l.level === 'error' || l.level === 3);
  fs.writeFileSync(out.replace(/\.png$/i, '') + '.json', JSON.stringify({ electron: process.versions.electron, info, st, errors, logs: logs.slice(-40) }, null, 1));
  app.exit(errors.length ? 1 : 0);
}

app.whenReady().then(() => {
  serveGame();
  const win = new BrowserWindow({
    width: 1280, height: 720, useContentSize: true, show: false, title: 'MORTAL', backgroundColor: '#000000', autoHideMenuBar: true,
    fullscreen: !windowed, kiosk: !windowed,
    webPreferences: { preload: path.join(__dirname, 'preload.cjs'), contextIsolation: true, sandbox: true, backgroundThrottling: false },
  });
  win.setMenu(null);
  win.once('ready-to-show', () => win.show());
  const logs = [];
  win.webContents.on('console-message', (e) => { logs.push({ level: e.level, message: e.message }); });
  win.webContents.on('render-process-gone', (_e, d) => { logs.push({ level: 'error', message: `renderer: ${d.reason}` }); if (smoke) app.exit(3); });
  ipcMain.on('mortal:quit', () => app.quit());
  win.loadURL('app://game/index.html');
  if (smoke) {
    win.webContents.once('did-finish-load', () => runSmoke(win, logs).catch((e) => { console.error(e); app.exit(4); }));
    setTimeout(() => app.exit(2), 90000);
  }
});

app.on('window-all-closed', () => app.quit());
