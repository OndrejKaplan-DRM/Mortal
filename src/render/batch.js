// batch.js — dávkové kreslení spritů instancemi. Dva programy: paletový (index → paleta, záblesk, tónování) a RGBA.
// Instance (16 floatů): cíl x,y,w,h | zdroj u0,v0,u1,v1 | řádek palety, záblesk, alfa, úhel | tón r,g,b,síla

import { program } from './gl.js';

const FLOATS = 16;
const CAP = 4096;

const VS = `#version 300 es
layout(location=0) in vec2 aCorner;
layout(location=1) in vec4 iDst;
layout(location=2) in vec4 iSrc;
layout(location=3) in vec4 iMisc;
layout(location=4) in vec4 iTint;
uniform vec2 uView;
out vec2 vUV; out float vRow; out float vFlash; out float vAlpha; out vec4 vTint;
void main(){
  vec2 c = aCorner;
  vec2 p = iDst.xy + c * iDst.zw;
  if (iMisc.w != 0.0) { // otočení kolem středu
    vec2 ctr = iDst.xy + 0.5 * iDst.zw;
    vec2 d = p - ctr; float s = sin(iMisc.w), k = cos(iMisc.w);
    p = ctr + vec2(d.x * k - d.y * s, d.x * s + d.y * k);
  }
  vUV = mix(iSrc.xy, iSrc.zw, c);
  vRow = iMisc.x; vFlash = iMisc.y; vAlpha = iMisc.z; vTint = iTint;
  gl_Position = vec4(p.x / uView.x * 2.0 - 1.0, 1.0 - p.y / uView.y * 2.0, 0.0, 1.0);
}`;

const FS_PAL = `#version 300 es
precision mediump float;
uniform sampler2D uTex; uniform sampler2D uPal;
in vec2 vUV; in float vRow; in float vFlash; in float vAlpha; in vec4 vTint;
out vec4 o;
void main(){
  float idx = floor(texture(uTex, vUV).r * 255.0 + 0.5);
  if (idx < 0.5) discard;
  vec4 c = texelFetch(uPal, ivec2(int(idx), int(vRow + 0.5)), 0);
  if (vTint.a < 0.0) c.rgb *= vTint.rgb; else c.rgb = mix(c.rgb, vTint.rgb, vTint.a); // záporná síla = násobení (text)
  c.rgb = mix(c.rgb, vec3(1.0), vFlash);
  o = vec4(c.rgb, vAlpha);
}`;

const FS_RGBA = `#version 300 es
precision mediump float;
uniform sampler2D uTex;
in vec2 vUV; in float vRow; in float vFlash; in float vAlpha; in vec4 vTint;
out vec4 o;
void main(){
  vec4 c = texture(uTex, vUV);
  if (c.a < 0.004) discard;
  if (vTint.a < 0.0) c.rgb *= vTint.rgb; else c.rgb = mix(c.rgb, vTint.rgb, vTint.a); // záporná síla = násobení (text)
  c.rgb = mix(c.rgb, vec3(1.0), vFlash);
  o = vec4(c.rgb, c.a * vAlpha);
}`;

export function createBatch(gl) {
  const progs = { pal: program(gl, VS, FS_PAL, 'pal'), rgba: program(gl, VS, FS_RGBA, 'rgba') };
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const quad = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, quad);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const inst = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, inst);
  gl.bufferData(gl.ARRAY_BUFFER, CAP * FLOATS * 4, gl.DYNAMIC_DRAW);
  for (let i = 0; i < 4; i++) {
    gl.enableVertexAttribArray(1 + i);
    gl.vertexAttribPointer(1 + i, 4, gl.FLOAT, false, FLOATS * 4, i * 16);
    gl.vertexAttribDivisor(1 + i, 1);
  }
  gl.bindVertexArray(null);
  const buf = new Float32Array(CAP * FLOATS);
  let n = 0;
  let curTex = null;
  let curPal = null;
  let curKind = null;
  let viewW = 640;
  let viewH = 360;
  let drawCalls = 0;
  let white = null;

  function flush() {
    if (!n) return;
    const pr = progs[curKind === 'index' ? 'pal' : 'rgba'];
    gl.useProgram(pr.p);
    gl.uniform2f(pr.u.uView, viewW, viewH);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, curTex.tex);
    gl.uniform1i(pr.u.uTex, 0);
    if (curKind === 'index') {
      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, curPal.tex);
      gl.uniform1i(pr.u.uPal, 1);
    }
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, inst);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, buf, 0, n * FLOATS);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
    gl.bindVertexArray(null);
    drawCalls++;
    n = 0;
  }

  /**
   * Nakreslí výřez textury. o: { x, y, w, h, sx, sy, sw, sh, flipX, pal, row, flash, alpha, angle, tint:[r,g,b,a] }
   * Souřadnice cíle v pixelech framebufferu (y dolů), zdroj v texelech.
   */
  function draw(t, o) {
    if (t !== curTex || (t.kind === 'index' && o.pal !== curPal) || n >= CAP) {
      flush();
      curTex = t;
      curPal = o.pal || null;
      curKind = t.kind;
    }
    const k = n * FLOATS;
    const u0 = (o.sx ?? 0) / t.w;
    const v0 = (o.sy ?? 0) / t.h;
    const u1 = ((o.sx ?? 0) + (o.sw ?? t.w)) / t.w;
    const v1 = ((o.sy ?? 0) + (o.sh ?? t.h)) / t.h;
    buf[k] = o.x; buf[k + 1] = o.y; buf[k + 2] = o.w ?? o.sw ?? t.w; buf[k + 3] = o.h ?? o.sh ?? t.h;
    buf[k + 4] = o.flipX ? u1 : u0; buf[k + 5] = v0; buf[k + 6] = o.flipX ? u0 : u1; buf[k + 7] = v1;
    buf[k + 8] = o.row ?? 0; buf[k + 9] = o.flash ?? 0; buf[k + 10] = o.alpha ?? 1; buf[k + 11] = o.angle ?? 0;
    const tn = o.tint;
    buf[k + 12] = tn ? tn[0] : 0; buf[k + 13] = tn ? tn[1] : 0; buf[k + 14] = tn ? tn[2] : 0; buf[k + 15] = tn ? tn[3] : 0;
    n++;
  }

  /** Plný obdélník barvou [r,g,b] 0–1 a alfou. */
  function rect(x, y, w, h, color, alpha = 1) {
    if (!white) {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([255, 255, 255, 255]));
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      white = { tex: t, w: 1, h: 1, kind: 'rgba' };
    }
    draw(white, { x, y, w, h, sx: 0, sy: 0, sw: 1, sh: 1, alpha, tint: [color[0], color[1], color[2], 1] });
  }

  return {
    begin(w, h) { viewW = w; viewH = h; drawCalls = 0; },
    draw,
    rect,
    flush,
    get drawCalls() { return drawCalls; },
    dispose() {
      gl.deleteBuffer(quad);
      gl.deleteBuffer(inst);
      gl.deleteVertexArray(vao);
      gl.deleteProgram(progs.pal.p);
      gl.deleteProgram(progs.rgba.p);
    },
  };
}
