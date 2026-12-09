// build.mjs — jeden příkaz z src/ do dist/: esbuild svazek, index.html, assety (bez zdrojových dat továren).
import { execSync } from 'node:child_process';
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { build } from 'esbuild';

const pkg = JSON.parse(readFileSync('package.json', 'utf8'));
let commit = '';
try { commit = execSync('git rev-parse --short HEAD', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); } catch { /* bez gitu */ }
const BUILD = { version: pkg.version, commit, date: new Date().toISOString().slice(0, 10) };

rmSync('dist', { recursive: true, force: true });
mkdirSync('dist', { recursive: true });
await build({
  entryPoints: ['src/main.js'], bundle: true, format: 'esm', target: 'chrome110', outfile: 'dist/game.js',
  minify: process.argv.includes('--min'), sourcemap: true, define: { __BUILD__: JSON.stringify(BUILD) }, logLevel: 'warning',
});
cpSync('web/index.html', 'dist/index.html');
cpSync('credits.json', 'dist/credits.json');
cpSync('LICENSE', 'dist/LICENSE.txt');
cpSync('assets', 'dist/assets', { recursive: true, filter: (src) => !/\.(blend|wav|psd|xcf)$/i.test(src) && !src.includes('/_src') });
writeFileSync('dist/BUILD.json', JSON.stringify(BUILD, null, 1));
console.log('dist/ hotovo', BUILD);
