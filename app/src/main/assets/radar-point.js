/* Pluie au-dessus d'un lieu pendant l'heure qui vient, d'après le radar prolongé. */
import { decode, flowOf, advect, look } from './radar-core.js';
const N = 512;
const get = async u => { const r = await fetch(u, { signal: AbortSignal.timeout(9000) }); if (!r.ok) throw new Error(r.status); return r; };
const bmp = async u => createImageBitmap(await (await get(u)).blob());
/* `early` reçoit ce que voit la dernière image, avant le calcul du déplacement. Rend { at, rates, obs } : mm/h à `at` (ms) puis toutes les 10 min pendant 1 h ; null sans radar. */
export async function nowcast(lat, lon, early) {
  if (Math.abs(lat) > 80) return null;
  const n = 64, X = (lon + 180) / 360 * n % n, r = lat * Math.PI / 180, Y = (1 - Math.asinh(Math.tan(r)) / Math.PI) / 2 * n;
  const x0 = Math.max(0, Math.min(n - 2, Math.round(X) - 1)), y0 = Math.max(0, Math.min(n - 2, Math.round(Y) - 1));
  const cv = new OffscreenCanvas(N, N), g = cv.getContext('2d', { willReadFrequently: true });
  const list = get('https://api.rainviewer.com/public/weather-maps.json').then(r => r.json()); list.catch(() => { });
  g.drawImage(await bmp(`https://tilecache.rainviewer.com/v2/coverage/0/256/6/${Math.floor(X)}/${Math.floor(Y)}/0/0_0.png`), 0, 0);
  if (g.getImageData(Math.floor((X % 1) * 256), Math.floor((Y % 1) * 256), 1, 1).data[3] > 127) return null;
  const j = await list, F = j.radar.past.slice(-5), at = F[F.length - 1].time * 1000;
  if (F.length < 5 || Date.now() - at > 30 * 60000) return null;
  const read = async f => {
    const b = await Promise.all([0, 1, 2, 3].map(i => bmp(`${j.host}${f.path}/256/6/${x0 + (i & 1)}/${y0 + (i >> 1)}/2/1_0.png`)));
    g.clearRect(0, 0, N, N); b.forEach((m, i) => g.drawImage(m, (i & 1) * 256, (i >> 1) * 256)); return decode(g.getImageData(0, 0, N, N).data);
  };
  const last = read(F[4]), older = Promise.all(F.slice(0, 4).map(read)); older.catch(() => { }); const now = await last;
  const seen = (la, lo) => { const q = la * Math.PI / 180, x = Math.floor(((lo + 180) / 360 * n - x0) * 256), y = Math.floor(((1 - Math.asinh(Math.tan(q)) / Math.PI) / 2 * n - y0) * 256); if (x < 0 || y < 0 || x >= N || y >= N) return 0; const v = now[y * N + x]; return v >= 38 ? 10 ** ((v - 55) / 16) : 0; }, obs = look(seen, lat, lon, at, 40075 / n / 256 * Math.cos(r));
  early?.(obs); const G = [...await older, now];
  const f = flowOf(G, N), px = Math.min(N - 2, Math.max(1, Math.floor((X - x0) * 256))), py = Math.min(N - 2, Math.max(1, Math.floor((Y - y0) * 256)));
  const rates = [0, 1, 2, 3, 4, 5, 6].map(k => { const a = k ? advect(G[4], N, f.v, f.C, k) : G[4]; let s = 0; for (let y = -1; y <= 1; y++) for (let x = -1; x <= 1; x++) { const v = a[(py + y) * N + px + x]; if (v >= 38) s += 10 ** ((v - 55) / 16); } return s / 9; });
  return { at, rates, obs };
}
