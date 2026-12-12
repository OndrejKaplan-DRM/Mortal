// server.mjs — Forge: místní server pro vývoj (dist/ + assets z repa) a spouštění továren z prohlížeče.
// npm run forge → http://localhost:8090/?dev&forge  (F1 = Forge). Jen 127.0.0.1; recepty a argumenty hlídá forge.py.
import { spawn } from 'node:child_process';
import { createReadStream, existsSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { dirname, extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const PORT = Number(process.env.PORT || 8090);
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png',
  '.webp': 'image/webp', '.ogg': 'audio/ogg', '.woff2': 'font/woff2', '.map': 'application/json' };
const FORGE = join(ROOT, 'tools/forge/forge.py');

function file(res, path) {
  const rel = normalize(decodeURIComponent(path)).replace(/^(\.\.[/\\])+/, '');
  // assets čte přímo z repa (čerstvé výstupy továren bez nového buildu), zbytek z dist/
  let f = rel.startsWith('/assets/') ? join(ROOT, rel) : join(ROOT, 'dist', rel);
  if (existsSync(f) && statSync(f).isDirectory()) f = join(f, 'index.html');
  if (!existsSync(f)) { res.writeHead(404); res.end('404'); return; }
  res.writeHead(200, { 'Content-Type': TYPES[extname(f)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  createReadStream(f).pipe(res);
}

function recipes(res) {
  const p = spawn('python3', [FORGE, 'list', '--json'], { cwd: ROOT });
  let out = '';
  p.stdout.on('data', (d) => { out += d; });
  p.on('close', () => { res.writeHead(200, { 'Content-Type': 'application/json' }); res.end(out || '[]'); });
}

function run(req, res) {
  let body = '';
  req.on('data', (d) => { body += d; });
  req.on('end', () => {
    let job;
    try { job = JSON.parse(body); } catch { res.writeHead(400); res.end('bad json'); return; }
    res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'no-store' });
    const p = spawn('python3', [FORGE, 'run', String(job.name), ...(job.args || []).map(String)], { cwd: ROOT }); // bez shellu
    p.stdout.on('data', (d) => res.write(d));
    p.stderr.on('data', (d) => res.write(d));
    p.on('close', (code) => res.end(`\n[exit ${code}]\n`));
  });
}

createServer((req, res) => {
  const url = req.url.split('?')[0];
  if (url === '/forge/recipes') recipes(res);
  else if (url === '/forge/run' && req.method === 'POST') run(req, res);
  else file(res, url);
}).listen(PORT, '127.0.0.1', () => console.log(`Forge: http://localhost:${PORT}/?dev&forge  (F1)`));
