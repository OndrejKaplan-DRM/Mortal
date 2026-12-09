// gl.js — WebGL 2: kontext, shadery, textury (indexové R8, RGBA, palety), framebuffer nízkého rozlišení.

export function createGL(canvas) {
  const gl = canvas.getContext('webgl2', {
    antialias: false, alpha: false, depth: false, stencil: false, premultipliedAlpha: false,
    preserveDrawingBuffer: false, powerPreference: 'high-performance',
  });
  if (!gl) throw new Error('WebGL 2 není k dispozici');
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  return gl;
}

export function program(gl, vsSrc, fsSrc, name = 'program') {
  const sh = (type, src) => {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(`${name}: ${gl.getShaderInfoLog(s)}`);
    return s;
  };
  const p = gl.createProgram();
  gl.attachShader(p, sh(gl.VERTEX_SHADER, vsSrc));
  gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fsSrc));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(`${name}: ${gl.getProgramInfoLog(p)}`);
  const u = {};
  const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) {
    const info = gl.getActiveUniform(p, i);
    u[info.name.replace(/\[0\]$/, '')] = gl.getUniformLocation(p, info.name);
  }
  return { p, u };
}

function tex(gl, filter = gl.NEAREST, wrap = gl.CLAMP_TO_EDGE) {
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
  return t;
}

/** Indexová textura (hodnota = index palety) z bajtů. */
export function textureR8(gl, data, w, h) {
  const t = tex(gl);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, w, h, 0, gl.RED, gl.UNSIGNED_BYTE, data);
  return { tex: t, w, h, kind: 'index' };
}

/** RGBA textura z obrázku / plátna / bajtů. */
export function textureRGBA(gl, src, w, h, { filter, repeat } = {}) {
  const t = tex(gl, filter || gl.NEAREST, repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE);
  if (src instanceof Uint8Array || src === null) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, src);
  else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, src);
  return { tex: t, w: w ?? src.width, h: h ?? src.height, kind: 'rgba' };
}

export function updateRGBA(gl, t, src) {
  gl.bindTexture(gl.TEXTURE_2D, t.tex);
  gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, src);
}

/** Palety: řádek = jedna paleta 256 barev (RGBA). rows: pole polí [r,g,b,a]. */
export function paletteTexture(gl, rows) {
  const h = Math.max(1, rows.length);
  const data = new Uint8Array(256 * h * 4);
  rows.forEach((row, y) => row.forEach((c, i) => data.set([c[0], c[1], c[2], c[3] ?? 255], (y * 256 + i) * 4)));
  const t = tex(gl);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 256, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, data);
  return { tex: t, w: 256, h, kind: 'palette', data };
}

export function framebuffer(gl, w, h) {
  const color = tex(gl);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
  const fb = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, color, 0);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return { fb, tex: color, w, h };
}

/** Dekóduje šedotónové PNG atlasu na bajty indexů (bez správy barev). */
export async function decodeIndexPNG(blob) {
  const bmp = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const c = new OffscreenCanvas(bmp.width, bmp.height);
  const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(bmp, 0, 0);
  const rgba = g.getImageData(0, 0, bmp.width, bmp.height).data;
  const out = new Uint8Array(bmp.width * bmp.height);
  for (let i = 0, j = 0; i < out.length; i++, j += 4) out[i] = rgba[j];
  bmp.close();
  return { data: out, w: c.width, h: c.height };
}
