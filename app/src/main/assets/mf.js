/* Météo-France : radar 500 m (lame d'eau 5 min) et PIAF (prévision de pluie à 3 h, 1 km, pas de 5 min).
   La clé personnelle est saisie dans l'appli ; elle n'est envoyée qu'aux deux adresses ci-dessous. */
const RADAR = 'https://public-api.meteofrance.fr/public/DPRadar/v1/mosaiques/METROPOLE/observations/LAME_D_EAU/produit?maille=500';
const PIAF = 'https://api.meteofrance.fr/pro/piaf/1.0/wcs/MF-NWP-HIGHRES-PIAF-001-FRANCE-WCS/GetCoverage?service=WCS&version=2.0.1&coverageid=TOTAL_PRECIPITATION_RATE__GROUND_OR_WATER_SURFACE___';
import { look } from './radar-core.js';
const MIN = 60000, STEP = 5 * MIN;
export const DOMAIN = { s: 41, w: -6, n: 51.5, e: 10.5 };
export const inside = (lat, lon) => lat > 41.1 && lat < 51.4 && lon > -5.8 && lon < 10.3;
export const cleanKey = s => (String(s).match(/[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}/) || [String(s).replace(/^\s*(apikey|bearer)\s*:?\s*/i, '').replace(/\s+/g, '')])[0];
export const getKey = () => { try { return localStorage.getItem('mfkey') || ''; } catch { return ''; } };
export const setKey = k => { try { k ? localStorage.setItem('mfkey', k) : localStorage.removeItem('mfkey'); } catch { } };

let slots = 6; const queue = [];
const enter = () => slots > 0 ? (slots--, Promise.resolve()) : new Promise(r => queue.push(r)), leave = () => { const n = queue.shift(); n ? n() : slots++; };
async function get(url, signal, key = getKey()) {
  await enter();
  try {
    for (let n = 0; ; n++) {
      signal?.throwIfAborted();
      const lim = AbortSignal.timeout(20000), r = await fetch(url, { headers: { apikey: key }, signal: signal && AbortSignal.any ? AbortSignal.any([signal, lim]) : signal || lim });
      if (r.ok) return await r.arrayBuffer();
      if ((r.status === 429 || r.status >= 500) && n < 3) { await new Promise(f => setTimeout(f, 1500 * 2 ** n)); continue; }
      const e = new Error('Météo-France ' + r.status); e.status = r.status; throw e;
    }
  } finally { leave(); }
}

/* ---- GRIB2 : grille régulière, compactage simple (le seul utilisé par PIAF) ---- */
export function readGrib(buf) {
  const d = new DataView(buf), sm = (o, n) => { const v = n === 4 ? d.getUint32(o) : d.getUint16(o), t = n === 4 ? 0x80000000 : 0x8000; return v >= t ? -(v - t) : v; };
  if (d.getUint32(0) !== 0x47524942) throw new Error('GRIB');
  const g = {}; let i = 16, R, E, D, bits;
  while (i + 5 <= d.byteLength && d.getUint32(i) !== 0x37373737) {
    const len = d.getUint32(i), s = d.getUint8(i + 4); if (!len) throw new Error('GRIB');
    if (s === 3) {
      if (d.getUint16(i + 12) !== 0 || d.getUint8(i + 71) !== 0) throw new Error('grille');
      g.w = d.getUint32(i + 30); g.h = d.getUint32(i + 34); g.n = sm(i + 46, 4) / 1e6; g.x = sm(i + 50, 4) / 1e6; if (g.x > 180) g.x -= 360; g.dx = d.getUint32(i + 63) / 1e6; g.dy = d.getUint32(i + 67) / 1e6;
    } else if (s === 5) { if (d.getUint16(i + 9) !== 0) throw new Error('compactage'); R = d.getFloat32(i + 11); E = sm(i + 15, 2); D = sm(i + 17, 2); bits = d.getUint8(i + 19); }
    else if (s === 6 && d.getUint8(i + 5) !== 255) throw new Error('masque');
    else if (s === 7) {
      const n = g.w * g.h, a = g.v = new Float32Array(n), k = 2 ** E, t = 10 ** -D;
      if (!bits) a.fill(R * t); else if (bits === 16) for (let q = 0, o = i + 5; q < n; q++, o += 2) a[q] = (R + d.getUint16(o) * k) * t;
      else for (let q = 0, p = 0; q < n; q++) { let v = 0; for (let b = 0; b < bits; b++, p++) v = v * 2 + (d.getUint8(i + 5 + (p >> 3)) >> (7 - (p & 7)) & 1); a[q] = (R + v * k) * t; }
    }
    i += len;
  }
  if (!g.v) throw new Error('GRIB'); return g;
}
/* Valeur interpolée ; null hors de la grille */
export function at(g, lat, lon) {
  const X = (lon - g.x) / g.dx, Y = (g.n - lat) / g.dy; if (X < 0 || Y < 0 || X > g.w - 1 || Y > g.h - 1) return null;
  const i = Math.min(g.w - 2, X | 0), j = Math.min(g.h - 2, Y | 0), u = X - i, v = Y - j, q = j * g.w + i;
  return (g.v[q] * (1 - u) + g.v[q + 1] * u) * (1 - v) + (g.v[q + g.w] * (1 - u) + g.v[q + g.w + 1] * u) * v;
}

/* ---- PIAF ---- */
const iso = t => new Date(t).toISOString().slice(0, 19) + 'Z', c2 = x => x.toFixed(2);
const piaf = (run, t, b, per) => PIAF + iso(run).replace(/:/g, '.') + '_' + per + `&subset=time(${iso(t)})&subset=lat(${c2(b.s)},${c2(b.n)})&subset=long(${c2(b.w)},${c2(b.e)})&format=application/wmo-grib`;
const around = (lat, lon) => ({ s: lat - .02, n: lat + .02, w: lon - .02, e: lon + .02 });
let known = null;
/* Dernier calcul publié : environ 10 min après son heure. */
export async function latestRun(signal, key) {
  if (known && !key && Date.now() - known.seen < 2 * MIN) return known.run;
  const start = Math.floor((Date.now() - 9 * MIN) / STEP) * STEP;
  for (let k = 0; k < 6; k++) {
    const run = start - k * STEP;
    try { await get(piaf(run, run + STEP, around(46, 2), 'PT5M'), signal, key); known = { run, seen: Date.now() }; return run; } catch (e) { if (e.status !== 404) throw e; }
  }
  throw new Error('PIAF indisponible');
}
export const checkKey = key => latestRun(null, key);
/* Pluie sur une zone, en mm/h, pendant les 5 min qui finissent à t */
export async function field(run, t, box, signal) { const g = readGrib(await get(piaf(run, t, box, 'PT5M'), signal)); for (let i = 0; i < g.v.length; i++) g.v[i] *= 12; return g; }
/* Cumuls par quart d'heure au-dessus d'un lieu : [{ end: ms, mm }] sur 3 h */
export async function point(lat, lon) {
  // Sans attendre la recherche du dernier calcul : on tente directement le plus récent possible.
  const newest = known && Date.now() - known.seen < 2 * MIN ? known.run : Math.floor((Date.now() - 9 * MIN) / STEP) * STEP, b = around(lat, lon);
  // Ces cumuls paraissent parfois plus tard que les images : on remonte jusqu'au dernier calcul complet.
  for (let k = 0; k < 8; k++) {
    const run = newest - k * STEP, ts = []; for (let q = 1; q <= 13; q++) { const t = run + q * 15 * MIN; if (t > Date.now()) ts.push(t); }
    const one = async t => ({ end: t, mm: at(readGrib(await get(piaf(run, t, b, 'PT15M'))), lat, lon) || 0 });
    try { const last = await one(ts.pop()); return [...await Promise.all(ts.map(one)), last]; } catch (e) { if (e.status !== 404) throw e; }
  }
  return null;
}

/* ---- Radar 500 m ---- */
/* Projection stéréographique polaire (WGS84, échelle vraie à 45° N) -> pixel de la mosaïque */
const A = 6378137, EC = .0818191908426215, tf = p => Math.tan(Math.PI / 4 - p / 2) / ((1 - EC * Math.sin(p)) / (1 + EC * Math.sin(p))) ** (EC / 2);
const P45 = Math.PI / 4, RHO = A * (Math.cos(P45) / Math.sqrt(1 - (EC * Math.sin(P45)) ** 2)) / tf(P45);
export function pixel(lat, lon, o) { const r = RHO * tf(lat * Math.PI / 180), l = lon * Math.PI / 180; return [(o.x0 + r * Math.sin(l)) / o.scale, (o.top - (o.y0 - r * Math.cos(l))) / o.scale]; }
export async function readRadar(buf) {
  const h5 = await import('./lib/jsfive.mjs'), f = new h5.File(buf, 'r'), wh = f.get('where').attrs, wt = f.get('dataset1/what').attrs, q = f.get('dataset1/data1/what').attrs, one = x => Array.isArray(x) || ArrayBuffer.isView(x) ? x[0] : x;
  const pd = String(one(wh.projdef)), num = k => +pd.match(new RegExp(k + '=([-\\d.]+)'))[1], date = String(one(wt.enddate)), hour = String(one(wt.endtime));
  const o = { w: +one(wh.xsize), h: +one(wh.ysize), scale: +one(wh.xscale), x0: num('x_0'), y0: num('y_0') };
  const [, ly] = pixel(+one(wh.UL_lat), +one(wh.UL_lon), { ...o, top: 0 }); o.top = -ly * o.scale; // haut de l'image
  o.v = f.get('dataset1/data1/data').value; o.k = +one(q.gain) * 12; o.none = +one(q.nodata); o.dry = +one(q.undetect);
  o.t = Date.UTC(+date.slice(0, 4), date.slice(4, 6) - 1, +date.slice(6, 8), +hour.slice(0, 2), +hour.slice(2, 4)); return o;
}
let shot = null; // dernière image, gardée 4 min et partagée entre la carte et la phrase
export function radar() {
  if (shot && Date.now() - shot.at < 4 * MIN) return shot.p;
  const s = shot = { at: Date.now(), p: get(RADAR).then(readRadar) }; s.p.catch(() => { if (shot === s) shot = null; }); return s.p;
}
export async function seen(lat, lon) { const o = await radar(); return look((a, b) => rain(o, a, b), lat, lon, o.t, .5); }
/* mm/h ; null hors de portée des radars */
export function rain(o, lat, lon) { const [x, y] = pixel(lat, lon, o), i = x | 0, j = y | 0; if (x < 0 || y < 0 || i >= o.w || j >= o.h) return null; const v = o.v[j * o.w + i]; return v === o.none ? null : v === o.dry ? 0 : v * o.k; }
/* Peint le radar sur une grille de latitudes et longitudes ; `fill` complète hors de portée. */
export function radarGrid(o, lats, lons, conv, fill) {
  const n = lons.length, out = new Uint8Array(lats.length * n), sn = lons.map(l => Math.sin(l * Math.PI / 180)), cs = lons.map(l => Math.cos(l * Math.PI / 180));
  for (let y = 0; y < lats.length; y++) {
    const r = RHO * tf(lats[y] * Math.PI / 180);
    for (let x = 0; x < n; x++) {
      const i = Math.floor((o.x0 + r * sn[x]) / o.scale), j = Math.floor((o.top - o.y0 + r * cs[x]) / o.scale), v = i < 0 || j < 0 || i >= o.w || j >= o.h ? o.none : o.v[j * o.w + i];
      out[y * n + x] = v === o.none ? (fill ? fill[y * n + x] : 0) : v === o.dry ? 0 : conv(v * o.k);
    }
  }
  return out;
}
export function fieldGrid(g, lats, lons, conv) {
  const n = lons.length, out = new Uint8Array(lats.length * n);
  for (let y = 0; y < lats.length; y++) for (let x = 0; x < n; x++) { const v = at(g, lats[y], lons[x]); if (v) out[y * n + x] = conv(v); }
  return out;
}
