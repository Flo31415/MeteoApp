/* Calculs du radar futur, sans affichage (testés à part).
   Une grille est un Uint8Array N×N : 0 = pas de pluie, sinon intensité dBZ + 32. */
const PAL_HEX = '6361591466635a1969665c1e6c685d246f6b5f29726e612e75706234787364397c75653e7f786744827b6949857d6a4e88806c548b826d598e856f5e928871649e93756eaa9e7978b6a97e82c2b4828ccec08796d2c48ba0d6c88faadacc93b4ded097be88ddeeff6cd1ebff51c5e8ff36bae5ff1baee2ff00a3e0ff009ad5ff0091caff0088bfff007fb4ff0077aaff0070a3ff00699cff006295ff005b8eff005588ff005180ff004e78ff004a70ff004768ffffee00ffffe000ffffd200ffffc500ffffb700ffffaa00ffff9f00ffff9500ffff8b00ffff8100ffff4400fff23600ffe62800ffd91b00ffcd0d00ffc10000ffa80000ff8f0000ff760000ff5d0000ffffaaffffff9fffffff95ffffff8bffffff81ffffff77ffffff6cffffff62ffffff58ffffff4effffffffffffffffffffffffffffffffffffffffffffffffffff'; // couleurs Rain Viewer « Universal Blue », de -10 à 70 dBZ
export const PAL = new Uint8Array(PAL_HEX.match(/../g).map(h => parseInt(h, 16)));
const near = new Map();
function level(r, g, b) {
  const k = r << 16 | g << 8 | b; let v = near.get(k); if (v !== undefined) return v;
  let best = 1e9; for (let i = 0; i < PAL.length; i += 4) { const d = (PAL[i] - r) ** 2 + (PAL[i + 1] - g) ** 2 + (PAL[i + 2] - b) ** 2; if (d < best) { best = d; v = i / 4 + 22; } }
  near.set(k, v); return v;
}
export function decode(rgba) { const out = new Uint8Array(rgba.length / 4); for (let i = 0, j = 0; i < rgba.length; i += 4, j++) if (rgba[i + 3] > 60) out[j] = level(rgba[i], rgba[i + 1], rgba[i + 2]); return out; }
export function paint(grid, rgba) {
  for (let i = 0, j = 0; i < grid.length; i++, j += 4) {
    const v = grid[i]; if (v < 38) { rgba[j + 3] = 0; continue; } // sous 6 dBZ : bruit
    const p = Math.min(v - 22, 80) * 4; rgba[j] = PAL[p]; rgba[j + 1] = PAL[p + 1]; rgba[j + 2] = PAL[p + 2]; rgba[j + 3] = PAL[p + 3];
  }
}
/* Ce que le radar voit ici et autour. f(lat, lon) rend des mm/h (null hors de portée), px = taille d'un pixel en km.
   Rend { t, here, km, dir } : mm/h sur place, distance et direction (degrés) de la pluie la plus proche à moins de 15 km. */
export function look(f, lat, lon, t, px) {
  const c = Math.cos(lat * Math.PI / 180), v = (x, y) => f(lat + y * px / 111.2, lon + x * px / 111.2 / c), n = Math.ceil(15 / px), o = { t, here: 0, km: null, dir: 0 };
  if (v(0, 0) === null) return null;
  for (let y = -1; y <= 1; y++) for (let x = -1; x <= 1; x++) o.here = Math.max(o.here, v(x, y) || 0);
  let best = 15; for (let y = -n; y <= n; y++) for (let x = -n; x <= n; x++) {
    const d = Math.hypot(x, y) * px; if (d >= best || !(v(x, y) >= .1)) continue;
    let k = 0; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (v(x + i, y + j) >= .1) k++;
    if (k >= 5) { best = o.km = d; o.dir = (Math.atan2(x, y) * 180 / Math.PI + 360) % 360; } // un pixel isolé est souvent un parasite
  }
  return o;
}
/* mm/h -> niveau, relation de Marshall-Palmer */
export const fromRate = r => r >= .1 ? Math.max(1, Math.min(102, Math.round(55 + 16 * Math.log10(r)))) : 0;

export function shrink(g, N, f) {
  const M = N / f, o = new Float32Array(M * M);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const v = g[y * N + x]; if (v > 32) o[(y / f | 0) * M + (x / f | 0)] += (v - 32) / (f * f); }
  return o;
}
/* Déplacement par blocs entre deux images réduites M×M ; rend des triplets [vx, vy, poids] sur une grille C×C. */
const CELL = 8, HALF = 8, REACH = 7;
export function motion(a, b, M) {
  const C = M / CELL, V = new Float32Array(C * C * 3), W = 2 * REACH + 1, sc = new Float32Array(W * W), B = 2 * HALF;
  for (let j = 0; j < C; j++) for (let i = 0; i < C; i++) {
    const y0 = Math.max(0, Math.min(M - B, j * CELL + CELL / 2 - HALF)), x0 = Math.max(0, Math.min(M - B, i * CELL + CELL / 2 - HALF));
    let wet = 0, bb = 0; for (let y = 0; y < B; y++) for (let x = 0; x < B; x++) { const v = b[(y0 + y) * M + x0 + x]; if (v > 5) wet++; bb += v * v; }
    wet /= B * B; if (wet < .03) continue;
    let best = 0, bi = -1;
    for (let dy = -REACH; dy <= REACH; dy++) for (let dx = -REACH; dx <= REACH; dx++) {
      let ab = 0, aa = 0;
      for (let y = 0; y < B; y++) { const ya = y0 + y + dy; if (ya < 0 || ya >= M) continue; for (let x = 0; x < B; x++) { const xa = x0 + x + dx; if (xa < 0 || xa >= M) continue; const u = a[ya * M + xa]; if (u) { ab += u * b[(y0 + y) * M + x0 + x]; aa += u * u; } } }
      const k = (dy + REACH) * W + dx + REACH, s = sc[k] = aa ? ab / Math.sqrt(aa * bb) : 0; if (s > best) { best = s; bi = k; }
    }
    if (best < .45) continue; const px = bi % W, py = bi / W | 0; if (!px || !py || px === W - 1 || py === W - 1) continue;
    const sub = (l, c, h) => { const d = l - 2 * c + h; return d < 0 ? Math.max(-.5, Math.min(.5, .5 * (l - h) / d)) : 0; };
    const w = best * best * Math.sqrt(wet), q = (j * C + i) * 3;
    V[q] = (REACH - px - sub(sc[bi - 1], best, sc[bi + 1])) * w; V[q + 1] = (REACH - py - sub(sc[bi - W], best, sc[bi + W])) * w; V[q + 2] = w;
  }
  return V;
}
/* Assemble plusieurs champs : écarte les valeurs aberrantes, puis lisse. Vitesse en pixels réduits par pas de 10 min. */
export function blend(fields, C) {
  const xs = [], ys = [], out = new Float32Array(C * C * 2), sum = new Float32Array(C * C * 3), med = a => a.sort((p, q) => p - q)[a.length >> 1] || 0;
  for (const V of fields) for (let q = 0; q < V.length; q += 3) if (V[q + 2]) { xs.push(V[q] / V[q + 2]); ys.push(V[q + 1] / V[q + 2]); }
  if (!xs.length) return out;
  const mx = med([...xs]), my = med([...ys]), mad = med(xs.map((x, i) => Math.abs(x - mx) + Math.abs(ys[i] - my))) + .5;
  for (const V of fields) for (let q = 0; q < V.length; q += 3) if (V[q + 2] && Math.abs(V[q] / V[q + 2] - mx) + Math.abs(V[q + 1] / V[q + 2] - my) <= 4 * mad) for (let e = 0; e < 3; e++) sum[q + e] += V[q + e];
  const S = 2.5, R = 7, K = []; for (let d = -R; d <= R; d++) K.push(Math.exp(-d * d / 2 / S / S)); const ks = K.reduce((p, c) => p + c);
  const pass = (src, sx, sy) => { const t = new Float32Array(src.length); for (let j = 0; j < C; j++) for (let i = 0; i < C; i++) for (let d = -R; d <= R; d++) { const x = i + d * sx, y = j + d * sy; if (x < 0 || y < 0 || x >= C || y >= C) continue; for (let e = 0; e < 3; e++) t[(j * C + i) * 3 + e] += src[(y * C + x) * 3 + e] * K[d + R] / ks; } return t; };
  const g = pass(pass(sum, 1, 0), 0, 1), P = .05;
  for (let c = 0; c < C * C; c++) { const w = g[c * 3 + 2] + P; out[c * 2] = (g[c * 3] + mx * P) / w; out[c * 2 + 1] = (g[c * 3 + 1] + my * P) / w; }
  return out;
}
/* Avance l'image N×N de k pas de 10 min en remontant les trajectoires. */
export function advect(src, N, v, C, k) {
  const u = C / N, f = N / (C * CELL), at = (x, y, e) => { x = Math.max(0, Math.min(C - 1.001, x * u - .5)); y = Math.max(0, Math.min(C - 1.001, y * u - .5)); const i = x | 0, j = y | 0, fx = x - i, fy = y - j, q = (j * C + i) * 2 + e; return ((v[q] * (1 - fx) + v[q + 2] * fx) * (1 - fy) + (v[q + 2 * C] * (1 - fx) + v[q + 2 * C + 2] * fx) * fy) * f; };
  const L = 64, G = N / L, D = new Float32Array((L + 1) * (L + 1) * 2);
  for (let j = 0; j <= L; j++) for (let i = 0; i <= L; i++) { let x = i * G, y = j * G; for (let s = 0; s < k; s++) { const vx = at(x, y, 0), vy = at(x, y, 1); x -= vx; y -= vy; } const q = (j * (L + 1) + i) * 2; D[q] = x; D[q + 1] = y; }
  const out = new Uint8Array(N * N);
  for (let y = 0; y < N; y++) { const j = y / G | 0, fy = y / G - j; for (let x = 0; x < N; x++) {
    const i = x / G | 0, fx = x / G - i, q = (j * (L + 1) + i) * 2, r = q + 2 * (L + 1), a = (1 - fx) * (1 - fy), b = fx * (1 - fy), c = (1 - fx) * fy, d = fx * fy;
    const sx = Math.round(D[q] * a + D[q + 2] * b + D[r] * c + D[r + 2] * d), sy = Math.round(D[q + 1] * a + D[q + 3] * b + D[r + 1] * c + D[r + 3] * d);
    if (sx >= 0 && sy >= 0 && sx < N && sy < N) out[y * N + x] = src[sy * N + sx];
  } }
  return out;
}
/* Images du plus ancien au plus récent -> champ de vitesse */
export function flowOf(grids, N, M = 256) { const r = grids.slice(-5).map(g => shrink(g, N, N / M)), f = []; for (let i = 1; i < r.length; i++) f.push(motion(r[i - 1], r[i], M)); return { v: blend(f, M / CELL), C: M / CELL }; }
