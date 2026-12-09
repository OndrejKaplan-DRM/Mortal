// renderer.js — framebuffer v logickém rozlišení × k, dávkování, zvětšení na obrazovku (celé násobky / ostré bilineární),
// otřes a záblesk obrazovky, obnova po ztrátě WebGL kontextu (textury se znovu nahrají ze zdrojů v registru).

import { VIEW_H, VIEW_W } from '../config.js';
import { createBatch } from './batch.js';
import { createGL, framebuffer, paletteTexture, program, textureR8, textureRGBA } from './gl.js';
import { createRng } from '../core/rng.js';

const visRng = createRng(97); // jen vizuální šum (otřes), mimo simulaci

const VS_FULL = `#version 300 es
layout(location=0) in vec2 aCorner;
uniform vec4 uRect; // x, y, w, h v pixelech plátna
uniform vec2 uCanvas;
out vec2 vUV;
void main(){
  vec2 p = uRect.xy + aCorner * uRect.zw;
  vUV = vec2(aCorner.x, 1.0 - aCorner.y);
  gl_Position = vec4(p.x / uCanvas.x * 2.0 - 1.0, 1.0 - p.y / uCanvas.y * 2.0, 0.0, 1.0);
}`;

const FS_SHARP = `#version 300 es
precision highp float;
uniform sampler2D uTex; uniform vec2 uTexSize; uniform vec2 uScale; uniform float uSharp;
in vec2 vUV; out vec4 o;
void main(){
  vec2 texel = vUV * uTexSize;
  if (uSharp > 0.5) {
    vec2 fl = floor(texel);
    vec2 cd = fract(texel) - 0.5;
    vec2 rr = 0.5 - 0.5 / uScale;
    vec2 f = (cd - clamp(cd, -rr, rr)) * uScale + 0.5;
    texel = fl + f;
  }
  o = vec4(texture(uTex, texel / uTexSize).rgb, 1.0);
}`;

export function createRenderer(canvas, { fbScale = 1, scaleMode = 'integer' } = {}) {
  let gl = createGL(canvas);
  let batch;
  let fb;
  let full;
  let quad;
  let vao;
  let lost = false;
  const registry = new Map(); // klíč → { make: () => textura, tex }
  const listeners = { lost: [], restored: [] };
  const fx = { shake: 0, shakeX: 0, shakeY: 0, flash: 0, flashColor: [1, 1, 1], fade: 0 };
  let k = fbScale;

  function initGPU() {
    batch = createBatch(gl);
    fb = framebuffer(gl, VIEW_W * k, VIEW_H * k);
    full = program(gl, VS_FULL, FS_SHARP, 'upscale');
    vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    quad = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, quad);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.bindVertexArray(null);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    for (const entry of registry.values()) entry.tex = entry.make(); // obnova textur
  }

  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    lost = true;
    listeners.lost.forEach((f) => f());
  });
  canvas.addEventListener('webglcontextrestored', () => {
    gl = createGL(canvas);
    lost = false;
    initGPU();
    listeners.restored.forEach((f) => f());
  });
  initGPU();

  function register(key, make) {
    const entry = { make, tex: make() };
    registry.set(key, entry);
    return () => registry.get(key).tex; // getter přežije obnovu kontextu
  }

  function resize() {
    const dpr = window.devicePixelRatio || 1;
    const w = Math.round(canvas.clientWidth * dpr);
    const h = Math.round(canvas.clientHeight * dpr);
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
  }

  function viewportRect() {
    const W = canvas.width;
    const H = canvas.height;
    let s = Math.min(W / VIEW_W, H / VIEW_H);
    if (scaleMode === 'integer' && s >= 1) s = Math.floor(s);
    const w = Math.round(VIEW_W * s);
    const h = Math.round(VIEW_H * s);
    return { x: Math.floor((W - w) / 2), y: Math.floor((H - h) / 2), w, h, s };
  }

  return {
    get gl() { return gl; },
    get k() { return k; },
    get lost() { return lost; },
    get drawCalls() { return batch.drawCalls; },
    fx,
    on(ev, fn) { listeners[ev].push(fn); },
    setScaleMode(m) { scaleMode = m; },
    /** Textury jdou přes registr, aby se po ztrátě kontextu nahrály znovu. */
    indexTexture: (key, data, w, h) => register(key, () => textureR8(gl, data, w, h)),
    rgbaTexture: (key, src, w, h, opts) => register(key, () => textureRGBA(gl, src, w, h, opts)),
    paletteTexture: (key, rows) => register(key, () => paletteTexture(gl, rows)),
    release(key) {
      const e = registry.get(key);
      if (e?.tex?.tex) gl.deleteTexture(e.tex.tex);
      registry.delete(key);
    },
    begin() {
      if (lost) return false;
      resize();
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb.fb);
      gl.viewport(0, 0, fb.w, fb.h);
      gl.clearColor(0, 0, 0, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      batch.begin(fb.w, fb.h);
      if (fx.shake > 0) {
        fx.shakeX = Math.round((visRng.next() * 2 - 1) * fx.shake);
        fx.shakeY = Math.round((visRng.next() * 2 - 1) * fx.shake * 0.6);
        fx.shake = Math.max(0, fx.shake - 0.35);
      } else {
        fx.shakeX = fx.shakeY = 0;
      }
      return true;
    },
    /** Kreslení v logických jednotkách (640×360); renderer je vynásobí k. */
    draw(t, o) {
      o.x = (o.x + (o.noShake ? 0 : fx.shakeX)) * k;
      o.y = (o.y + (o.noShake ? 0 : fx.shakeY)) * k;
      o.w = (o.w ?? o.sw ?? t.w) * k;
      o.h = (o.h ?? o.sh ?? t.h) * k;
      batch.draw(t, o);
    },
    rect(x, y, w, h, color, alpha = 1) { batch.rect(x * k, y * k, w * k, h * k, color, alpha); },
    flush: () => batch.flush(),
    end() {
      if (fx.flash > 0) {
        batch.rect(0, 0, fb.w, fb.h, fx.flashColor, Math.min(1, fx.flash));
        fx.flash = Math.max(0, fx.flash - 0.08);
      }
      if (fx.fade > 0) batch.rect(0, 0, fb.w, fb.h, [0, 0, 0], Math.min(1, fx.fade));
      batch.flush();
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clearColor(0, 0, 0, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      const r = viewportRect();
      gl.useProgram(full.p);
      gl.uniform4f(full.u.uRect, r.x, r.y, r.w, r.h);
      gl.uniform2f(full.u.uCanvas, canvas.width, canvas.height);
      gl.uniform2f(full.u.uTexSize, fb.w, fb.h);
      gl.uniform2f(full.u.uScale, r.w / fb.w, r.h / fb.h);
      const sharp = scaleMode !== 'integer' && (r.w % fb.w !== 0);
      gl.uniform1f(full.u.uSharp, sharp ? 1 : 0);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, fb.tex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, sharp ? gl.LINEAR : gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, sharp ? gl.LINEAR : gl.NEAREST);
      gl.uniform1i(full.u.uTex, 0);
      gl.bindVertexArray(vao);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      gl.bindVertexArray(null);
    },
    /** Pro testy a snímky: přečte framebuffer (logický obraz) jako RGBA. */
    readFramebuffer() {
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb.fb);
      const out = new Uint8Array(fb.w * fb.h * 4);
      gl.readPixels(0, 0, fb.w, fb.h, gl.RGBA, gl.UNSIGNED_BYTE, out);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return { data: out, w: fb.w, h: fb.h };
    },
    dispose() {
      for (const key of [...registry.keys()]) this.release(key);
      batch.dispose();
      gl.deleteFramebuffer(fb.fb);
      gl.deleteTexture(fb.tex);
      gl.deleteBuffer(quad);
      gl.deleteVertexArray(vao);
      gl.deleteProgram(full.p);
    },
  };
}
