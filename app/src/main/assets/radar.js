/* Radar : dernière heure observée, suite extrapolée (ou PIAF de Météo-France avec une clé), puis modèles météo. */
import * as maplibregl from './lib/maplibre-gl.mjs';
import { decode, paint, flowOf, advect, fromRate } from './radar-core.js';
import * as MF from './mf.js';

const S3 = 'https://openmeteo.s3.amazonaws.com/data_spatial/', N = 1024, EMPTY = new Uint8Array(N * N);
/* Modèles publiés sous forme de carte, du plus fin au plus large ; l'IFS couvre le monde entier. */
const SPATIAL = [
  ['FR MC AD BE LU ES DE', 'meteofrance_arome_france_hd', 'AROME HD'], ['CH LI', 'meteoswiss_icon_ch1', 'ICON-CH1'], ['AT', 'geosphere_claef_austria', 'C-LAEF'],
  ['CZ', 'chmi_aladin_cz_1km', 'ALADIN CZ'], ['PL SK HU SI HR', 'chmi_aladin_central_europe_2km', 'ALADIN'], ['GB IE IM JE GG', 'ukmo_uk_deterministic_2km', 'UKV'],
  ['NL', 'knmi_harmonie_arome_netherlands', 'HARMONIE NL'], ['DK IS FO', 'dmi_harmonie_arome_europe', 'HARMONIE'], ['NO SE FI', 'metno_nordic_pp', 'Nordic'],
  ['IT SM VA', 'italia_meteo_arpae_icon_2i', 'ICON-2I'], ['US', 'ncep_hrrr_conus', 'HRRR'], ['CA', 'cmc_gem_hrdps', 'HRDPS'], ['JP', 'jma_msm', 'MSM']];
const WORLD = ['ecmwf_ifs', 'IFS'];

let map, styled = null, marker, ui, place, cc, offset, seq = 0, region = null, steps = [], cur = 0, want = 0, playing = null, om = null, abort = null;
const canvas = document.createElement('canvas'); canvas.width = canvas.height = N;
const ctx = canvas.getContext('2d'), image = ctx.createImageData(N, N);

const lonX = l => (l + 180) / 360, latY = l => { const r = Math.max(-85, Math.min(85, l)) * Math.PI / 180; return (1 - Math.asinh(Math.tan(r)) / Math.PI) / 2; };
const xLon = x => x * 360 - 180, yLat = y => Math.atan(Math.sinh(Math.PI * (1 - 2 * y))) * 180 / Math.PI;
/* Zone calculée : 2×2 tuiles de 512 px autour du centre de la carte. */
function regionAt(lng, lat, zoom) {
  // La carte n'accepte pas d'image à cheval sur la ligne de changement de date.
  const z = Math.max(2, Math.min(7, Math.round(zoom) - 1)), n = 2 ** z, x = Math.max(0, Math.min(n - 2, Math.round((lonX(lng) % 1 + 1) % 1 * n) - 1)), y = Math.max(0, Math.min(n - 2, Math.round(latY(lat) * n) - 1));
  return { z, n, x, y, id: [z, x, y].join('/') };
}
const corners = r => { const w = xLon(r.x / r.n), e = xLon((r.x + 2) / r.n), a = yLat(r.y / r.n), b = yLat((r.y + 2) / r.n); return [[w, a], [e, a], [e, b], [w, b]]; };

async function get(u, signal) { for (let n = 0; ; n++) try { return await fetch(u, { signal: AbortSignal.any ? AbortSignal.any([signal, AbortSignal.timeout(8000 + 6000 * n)]) : signal }); } catch (e) { if (signal.aborted || n > 1) throw e; } }
async function json(u, signal = new AbortController().signal) { const r = await get(u, signal); if (!r.ok) throw new Error(r.status); return r.json(); }
async function bitmap(u, signal) { const r = await get(u, signal); if (!r.ok) throw new Error(r.status); return createImageBitmap(await r.blob()); }

async function tiles(r, url, signal) {
  const c = new OffscreenCanvas(N, N), g = c.getContext('2d', { willReadFrequently: true });
  await Promise.all([0, 1, 2, 3].map(async i => { const dx = i & 1, dy = i >> 1, b = await bitmap(url(((r.x + dx) % r.n + r.n) % r.n, r.y + dy), signal); g.drawImage(b, dx * 512, dy * 512, 512, 512); }));
  return g.getImageData(0, 0, N, N).data;
}

/* ---- Modèles ---- */
async function library() {
  if (!om) om = import('./lib/om/index.mjs').then(M => ({ M, reader: M.getProtocolInstance(M.defaultOmProtocolSettings).omFileReader })).catch(e => { om = null; throw e; });
  return om;
}
const meta = {};
async function latest(model, signal) { const m = meta[model]; if (m && Date.now() - m.at < 15 * 60000) return m.j; const j = await json(S3 + model + '/latest.json', signal); meta[model] = { at: Date.now(), j }; return j; }
const two = x => String(x).padStart(2, '0');
function fileOf(model, ref, t) {
  const a = new Date(ref), b = new Date(t);
  return `${S3}${model}/${a.getUTCFullYear()}/${two(a.getUTCMonth() + 1)}/${two(a.getUTCDate())}/${two(a.getUTCHours())}${two(a.getUTCMinutes())}Z/${b.getUTCFullYear()}-${two(b.getUTCMonth() + 1)}-${two(b.getUTCDate())}T${two(b.getUTCHours())}${two(b.getUTCMinutes())}.om`;
}
const Q = 256;
/* Lit un modèle sur la zone et l'échantillonne en Q×Q (mm/h). NaN hors du domaine. */
async function sample(model, t, r, signal) {
  const { M, reader } = await library(), dom = M.domainOptions.find(d => d.value === model), j = await latest(model, signal);
  if (!dom || !j.valid_times.some(v => Date.parse(v) === t)) return null;
  const [[w, north], , [e, south]] = corners(r), wrap = w < -180 || e > 180;
  const g0 = M.GridFactory.create(dom.grid), ranges = wrap ? null : g0.getCoveringRanges(south, w, north, e);
  if (ranges && ranges.some(x => !(x.end > x.start))) return null;
  const { values } = await reader.readVariable(fileOf(model, j.reference_time, t), 'precipitation', ranges, signal, { deltaTimeHours: 1, domain: dom });
  if (!values) return null;
  const g = M.GridFactory.create(dom.grid, ranges), out = new Float32Array(Q * Q);
  for (let y = 0; y < Q; y++) { const lat = yLat((r.y + (y + .5) * 2 / Q) / r.n); for (let x = 0; x < Q; x++) { let lon = xLon((r.x + (x + .5) * 2 / Q) / r.n); lon = ((lon + 540) % 360) - 180; out[y * Q + x] = g.getLinearInterpolatedValue(values, lat, lon); } if (y % 32 === 31) await 0; }
  return out;
}
function enlarge(a) { // Q×Q mm/h -> N×N niveaux, interpolation bilinéaire
  const out = new Uint8Array(N * N), f = Q / N;
  for (let y = 0; y < N; y++) { const Y = Math.max(0, Math.min(Q - 1.001, (y + .5) * f - .5)), j = Y | 0, v = Y - j; for (let x = 0; x < N; x++) { const X = Math.max(0, Math.min(Q - 1.001, (x + .5) * f - .5)), i = X | 0, u = X - i, q = j * Q + i; const r = (a[q] * (1 - u) + a[q + 1] * u) * (1 - v) + (a[q + Q] * (1 - u) + a[q + Q + 1] * u) * v; out[y * N + x] = r >= .1 ? fromRate(r) : 0; } }
  return out;
}
async function modelGrid(s, r, signal) {
  let a = null, name = null;
  if (r.fine) { try { a = await sample(r.fine[0], s.t, r, signal); name = r.fine[1]; } catch (e) { if (signal.aborted) throw e; } }
  let holes = a ? 0 : Q * Q; if (a) for (const v of a) if (!(v >= 0)) holes++;
  if (holes > Q * Q * .01) {
    const b = await sample(WORLD[0], s.t, r, signal); if (!b && !a) throw new Error('modèle');
    if (!a || holes > Q * Q * .98) { a = b; name = WORLD[1]; } else if (b) { for (let i = 0; i < a.length; i++) if (!(a[i] >= 0)) a[i] = b[i]; name += ' et ' + WORLD[1]; }
  }
  for (let i = 0; i < a.length; i++) if (!(a[i] >= 0)) a[i] = 0;
  s.model = name; return enlarge(a);
}

/* ---- Météo-France ---- */
let shot = null; // dernière image à 500 m, gardée 4 min
function radar500(signal) {
  if (shot && Date.now() - shot.at < 4 * 60000) return shot.p;
  const s = shot = { at: Date.now(), p: MF.radar(signal) }; s.p.catch(() => { if (shot === s) shot = null; }); return s.p;
}
const axes = r => { const a = [], b = []; for (let i = 0; i < N; i++) { const f = (i + .5) * 2 / N; a.push(yLat((r.y + f) / r.n)); b.push(xLon((r.x + f) / r.n)); } return [a, b]; };
function mfBox() { // vue actuelle, avec une marge pour se déplacer un peu
  const b = map.getBounds(), dx = b.getEast() - b.getWest(), dy = b.getNorth() - b.getSouth(), w = Math.max(dx * .25, (1.4 - dx) / 2), h = Math.max(dy * .25, (1.2 - dy) / 2), D = MF.DOMAIN;
  return { s: Math.max(D.s, b.getSouth() - h), n: Math.min(D.n, b.getNorth() + h), w: Math.max(D.w, b.getWest() - w), e: Math.min(D.e, b.getEast() + w) };
}
const mfReady = () => { const c = map.getCenter(); return !!MF.getKey() && MF.inside(c.lat, c.lng) && map.getZoom() >= 5.9; };
function outOfBox(b) { const v = map.getBounds(), D = MF.DOMAIN; return Math.max(v.getSouth(), D.s) < b.s - .01 || Math.min(v.getNorth(), D.n) > b.n + .01 || Math.max(v.getWest(), D.w) < b.w - .01 || Math.min(v.getEast(), D.e) > b.e + .01; }

/* ---- Étapes ---- */
async function covered(c, signal) { // y a-t-il un radar à cet endroit ?
  const z = 6, n = 64, X = ((lonX(c.lng) % 1 + 1) % 1) * n, Y = latY(c.lat) * n;
  const b = await bitmap(`https://tilecache.rainviewer.com/v2/coverage/0/256/${z}/${Math.floor(X)}/${Math.floor(Y)}/0/0_0.png`, signal), g = new OffscreenCanvas(1, 1).getContext('2d');
  g.drawImage(b, -Math.floor((X % 1) * 256), -Math.floor((Y % 1) * 256)); return g.getImageData(0, 0, 1, 1).data[3] < 128;
}
async function build(r) {
  const id = ++seq; abort?.abort(); abort = new AbortController(); const signal = abort.signal;
  const keepT = steps[cur]?.t, first = !region; region = r; ui.time.textContent = 'Chargement du radar…'; ui.note.textContent = '';
  const near = regionAt(place.lon, place.lat, map.getZoom()).id === r.id, m = map.getCenter();
  const code = near ? cc : chainCountry(m.lat, m.lng); r.fine = (SPATIAL.find(s => s[0].split(' ').includes(code)) || []).slice(1); if (!r.fine.length) r.fine = null;
  let past = [], radar = false, run = 0, trouble = '';
  r.box = mfReady() ? mfBox() : null;
  if (r.box) try { run = await MF.latestRun(signal); } catch (e) { if (signal.aborted) return; r.box = null; r.failed = true; trouble = e.status === 401 || e.status === 403 ? 'Clé Météo-France refusée ou expirée : radar habituel affiché.' : 'Météo-France ne répond pas : radar habituel affiché.'; }
  ui.offer(!MF.getKey() && MF.inside(m.lat, m.lng));
  try {
    const j = await json('https://api.rainviewer.com/public/weather-maps.json', signal); radar = await covered(m, signal).catch(() => true);
    // Dernière heure seulement : le service limite le nombre d'images par minute.
    if (radar) past = j.radar.past.slice(-7).map(f => ({ t: f.time * 1000, kind: 'radar', url: (x, y) => `${j.host}${f.path}/512/${r.z}/${x}/${y}/2/1_0.png` }));
  } catch (e) { if (signal.aborted) return; }
  if (id !== seq) return;
  const now = Date.now(), last = past.length ? past[past.length - 1] : null, fut = [];
  if (r.box) {
    past = past.filter(p => now - p.t < 75 * 60000); past.push({ t: last ? last.t : now, kind: 'mf500', url: last?.url });
    const M5 = 300000, a = Math.floor(now / M5) * M5 + M5, end = run + 195 * 60000;
    for (let t = a; t <= end; t += t < a + 3600000 ? 2 * M5 : 3 * M5) fut.push({ t, kind: 'piaf', run });
  } else if (last && now - last.t < 40 * 60000) for (let k = 1; k <= 6; k++) fut.push({ t: last.t + k * 600000, kind: 'flow', k }); else past = [];
  const H = 3600000, from = fut.length ? fut[fut.length - 1].t : now, mod = []; for (let t = Math.floor((from + (r.box ? H / 2 : 0)) / H) * H + H, i = 0; i < (r.box ? 9 : 12); i++, t += H) mod.push({ t, kind: 'model' });
  steps = [...past, ...fut, ...mod]; const nowI = Math.max(0, past.length - 1);
  ui.zones(past.length, fut.length, mod.length, !!r.box); ui.pos.max = steps.length - 1;
  let at = nowI; if (!first && keepT) at = steps.reduce((b, s, i) => Math.abs(s.t - keepT) < Math.abs(steps[b].t - keepT) ? i : b, 0);
  if (trouble) ui.note.textContent = trouble; else if (!radar && !r.box) ui.note.textContent = "Pas de radar accessible à cet endroit : la carte montre les prévisions des modèles.";
  await show(at);
}
let flowJob = null;
function grid(i) {
  const s = steps[i], r = region, signal = abort.signal; if (!s) return Promise.reject(new Error());
  if (s.p) return s.p;
  const last = steps.findLastIndex(x => x.kind === 'radar');
  s.p = s.kind === 'radar' ? tiles(r, s.url, signal).then(decode)
    : s.kind === 'flow' ? (async () => { const g = await Promise.all([4, 3, 2, 1, 0].map(d => grid(last - d))); if (flowJob?.r !== r) flowJob = { r, f: flowOf(g, N, r.z > 6 ? 128 : 256) }; return advect(g[4], N, flowJob.f.v, flowJob.f.C, s.k); })()
    : s.kind === 'mf500' ? (async () => {
      const quick = s.url ? tiles(r, s.url, signal).then(decode).catch(() => null) : null, o = await radar500(signal).catch(() => null), base = await quick;
      if (!o) { if (!base) throw new Error('radar'); s.kind = 'radar'; ui.note.textContent = 'Radar 500 m momentanément indisponible : radar habituel affiché.'; setTimeout(() => { s.p = null; }, 60000); return base; }
      s.t = o.t; const [la, lo] = axes(r); return MF.radarGrid(o, la, lo, fromRate, base);
    })()
    : s.kind === 'piaf' ? MF.field(s.run, s.t, r.box, signal).then(g => { const [la, lo] = axes(r); return MF.fieldGrid(g, la, lo, fromRate); })
    : modelGrid(s, r, signal);
  s.p.catch(() => { s.p = null; }); return s.p;
}
const hm = t => { const d = new Date(t + offset * 1000), m = d.getUTCMinutes(); return d.getUTCHours() + ' h' + (m ? ' ' + two(m) : ''); };
function label(s) {
  const d = Math.round((s.t - Date.now()) / 60000);
  if (s.kind === 'model') return [`De ${hm(s.t - 3600000)} à ${hm(s.t)}`, 'Prévision ' + (s.model || '')];
  if (s.kind === 'piaf') return [hm(s.t), `Prévision Météo-France, dans ${Math.max(0, d)} min`];
  if (s.kind === 'mf500') return [hm(s.t), `Radar Météo-France 500 m, il y a ${Math.max(0, -d)} min`];
  return [hm(s.t), s.kind === 'radar' ? (d > -1 ? 'Radar, maintenant' : `Radar, il y a ${-d} min`) : d < 1 ? 'Radar prolongé, maintenant' : `Radar prolongé, dans ${d} min`];
}
function draw(g) {
  paint(g, image.data); ctx.putImageData(image, 0, 0); const s = map.getSource('rain'); if (!s) return;
  s.setCoordinates(corners(region)); s.play(); s.pause(); map.triggerRepaint();
}
async function show(i) {
  want = i; ui.pos.value = i; const id = seq, s = steps[i]; if (!s) return false;
  const [a, b] = label(s); ui.time.textContent = a; ui.kind.textContent = s.p && s.done ? b : 'Chargement…';
  try {
    if (s.kind === 'mf500' && !s.done && s.url) tiles(region, s.url, abort.signal).then(d => { if (id === seq && want === i && !s.done) draw(decode(d)); }).catch(() => {}); // aperçu immédiat
    const g = await grid(i); if (id !== seq || want !== i) return false;
    s.done = true; cur = i; draw(g); [ui.time.textContent, ui.kind.textContent] = label(s); grid(Math.min(i + 1, steps.length - 1)).catch(() => {}); return true;
  } catch (e) { if (id === seq && want === i) { draw(EMPTY); ui.kind.textContent = s.kind === 'piaf' && navigator.onLine ? 'Météo-France ne répond pas. Réessaie dans un instant.' : 'Image indisponible. Vérifie ta connexion.'; } return false; }
}
export function stop() { clearTimeout(playing); playing = null; ui?.playing(false); }
function play() {
  if (playing) return stop(); ui.playing(true); if (cur >= steps.length - 1) cur = -1;
  const next = async () => { const i = cur + 1; if (i >= steps.length) return stop(); await show(i); if (playing && cur !== i) cur = i; if (playing) playing = setTimeout(next, steps[i]?.kind === 'model' ? 900 : 550); };
  playing = 1; next();
}

/* ---- Carte ---- */
let chainCountry = () => '';
/* Fond « bright » d'OpenFreeMap, repeint en teintes douces pour laisser ressortir la pluie. */
const PALETTE = {
  light: { land: '#F7F4EE', town: '#EFEBE3', green: '#DDEBD2', wood: '#CFE3C2', sand: '#F3EACB', water: '#B5D8EE', build: '#E6E0D6', road: '#FFFFFF', main: '#FCE9BE', big: '#F8D48F', edge: '#DDD4C6', rail: '#CFC9BF', border: '#A79FB5', text: '#26303B', soft: '#5C6875', halo: '#FFFFFFDD', wtext: '#3F78A3' },
  dark: { land: '#222B37', town: '#293341', green: '#243730', wood: '#21352C', sand: '#3A372B', water: '#101A27', build: '#303B4A', road: '#3D4A5C', main: '#4A596E', big: '#5D6E86', edge: '#1B232E', rail: '#3B4656', border: '#7C88A0', text: '#E3EAF2', soft: '#A9B6C5', halo: '#141B25DD', wtext: '#7FA9CB' }
};
const styles = {};
async function mapStyle(dark) {
  const k = dark ? 'dark' : 'light'; if (styles[k]) return styles[k];
  const st = await json('https://tiles.openfreemap.org/styles/bright'), P = PALETTE[k];
  st.layers = st.layers.filter(l => !/^poi_|shield|oneway|hatching|commercial|industrial|hospital|school|cemetery|railway-(transit|service)|cablecar|ice-shelf/.test(l.id));
  for (const l of st.layers) {
    const p = l.paint ||= {}, id = l.id;
    if (l.type === 'background') p['background-color'] = P.land;
    else if (l.type === 'fill') {
      delete p['fill-outline-color']; delete p['fill-pattern'];
      p['fill-color'] = /^water/.test(id) ? P.water : /wood/.test(id) ? P.wood : /grass|park/.test(id) ? P.green : /sand/.test(id) ? P.sand : /residential|suburb|railway|aeroway|highway-area/.test(id) ? P.town : /building/.test(id) ? P.build : /glacier/.test(id) ? (dark ? '#3A4655' : '#FFFFFF') : P.land;
      if (/wood/.test(id)) p['fill-opacity'] = .8;
    } else if (l.type === 'line') p['line-color'] = /^waterway/.test(id) ? P.water : /boundary/.test(id) ? P.border : /casing/.test(id) ? P.edge : /railway/.test(id) ? P.rail : /motorway/.test(id) ? P.big : /primary|trunk|secondary|link/.test(id) ? P.main : /ferry/.test(id) ? P.wtext : P.road;
    else if (l.type === 'symbol') {
      const w = /^water/.test(id), t = l.layout?.['text-field']; p['text-color'] = w ? P.wtext : /highway|label_other|village|state|airport/.test(id) ? P.soft : P.text; p['text-halo-color'] = P.halo; p['text-halo-width'] = 1.4;
      if (t && /name/.test(JSON.stringify(t))) l.layout['text-field'] = ['coalesce', ['get', 'name:fr'], ['get', 'name:latin'], ['get', 'name']];
    }
  }
  return styles[k] = st;
}
function addRain() {
  if (map.getSource('rain')) return;
  const L = map.getStyle().layers;
  map.addSource('rain', { type: 'canvas', canvas, coordinates: corners(region || regionAt(place.lon, place.lat, map.getZoom())), animate: false });
  map.addLayer({ id: 'rain', type: 'raster', source: 'rain', paint: { 'raster-opacity': .75, 'raster-fade-duration': 0 } }, L.find(l => /^boundary/.test(l.id) || l.type === 'symbol')?.id);
}
export async function open(o) {
  ui = o.ui; place = o.place; cc = o.cc; offset = o.offset; chainCountry = o.country; stop();
  const style = await mapStyle(o.dark), at = [place.lon, place.lat], zoom = MF.getKey() && MF.inside(place.lat, place.lon) ? 7.5 : 6.5;
  if (!map) {
    styled = style;
    map = new maplibregl.Map({ container: o.box, style, center: at, zoom, minZoom: 2.5, maxZoom: 16, attributionControl: false, dragRotate: false, pitchWithRotate: false, touchPitch: false, renderWorldCopies: true });
    map.touchZoomRotate.disableRotation(); map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right'); map.addControl(new maplibregl.AttributionControl({ compact: false, customAttribution: '<a href="https://www.rainviewer.com/">Rain Viewer</a> · <a href="https://open-meteo.com">Open-Meteo</a> · Météo-France' }));
    const el = document.createElement('div'); el.className = 'pin'; marker = new maplibregl.Marker({ element: el }).setLngLat(at).addTo(map);
    map.on('style.load', () => { addRain(); if (steps[cur]?.done) grid(cur).then(draw); });
    map.on('moveend', () => { if (ui.hidden() || !region) return; const c = map.getCenter(), r = regionAt(c.lng, c.lat, map.getZoom()); if (r.id !== region.id || (region.box ? !mfReady() || outOfBox(region.box) : mfReady() && !region.failed)) { stop(); build(r); } });
    ui.play.onclick = play; ui.pos.oninput = e => { stop(); show(+e.target.value); };
    window.radarState = () => ({ cur, steps: steps.map(s => [s.kind, s.t, !!s.done, s.model]), region: region?.id, wet: steps[cur]?.done ? undefined : null });
  } else { map.resize(); if (styled !== style) { styled = style; map.setStyle(style); } map.jumpTo({ center: at, zoom }); marker.setLngLat(at); }
  region = null; steps = []; cur = 0;
  if (!map.isStyleLoaded()) await Promise.race([new Promise(r => map.once('style.load', r)), new Promise(r => setTimeout(r, 8000))]);
  addRain(); draw0(); await build(regionAt(place.lon, place.lat, map.getZoom()));
}
function draw0() { region = null; ctx.clearRect(0, 0, N, N); const s = map.getSource('rain'); if (s) { s.play(); s.pause(); } }
