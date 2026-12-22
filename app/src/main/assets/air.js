/* Mesures réelles des stations françaises (réseau des AASQA, base Geod'air, LCSQA).
   Un fichier national par jour, trié par code de station : on n'en lit que les morceaux utiles. */
// Validité : 1 à 4 = valable (4 : ozone, nouvel étalon), -1 = invalide.
const COL = { t0: 0, t1: 1, site: 5, p: 8, v: 15 }, KEY = { 'PM2.5': 'pm2_5', PM10: 'pm10', NO2: 'nitrogen_dioxide', O3: 'ozone' };
let list = null;
const stations = async () => list ||= await (await fetch('stations.json')).json();
const km = (a, b, c, d) => 111.2 * Math.hypot(a - c, (b - d) * Math.cos(a * Math.PI / 180));
const fields = l => l.replace(/^"|"\r?$/g, '').split('";"');
async function piece(day, a, b) { // octets a..b ; la partie Android relaie vers files.data.gouv.fr
  const r = await fetch(`e2/${day.slice(0, 4)}/FR_E2_${day}.csv`, { headers: { Range: `bytes=${a}-${b}` }, signal: AbortSignal.timeout(12000), cache: 'no-store' });
  if (r.status !== 206) throw new Error('mesures ' + r.status);
  return { text: new TextDecoder().decode(await r.arrayBuffer()), size: +(r.headers.get('content-range') || '').split('/')[1] };
}
/* Première ligne complète après l'octet a */
const siteAt = async (day, a) => { const t = (await piece(day, a, a + 1500)).text, i = t.indexOf('\n'); return i < 0 ? null : fields(t.slice(i + 1).split('\n')[0])[COL.site]; };
async function rows(day, code, guess) {
  const { size } = await piece(day, 0, 10); let lo = 0, hi = size, first = true;
  // Recherche par 8 sondages simultanés, d'abord autour de la place habituelle de la station.
  while (hi - lo > 50000) {
    const A = first ? Math.max(0, (guess - .03) * size) : lo, B = first ? Math.min(size - 2000, (guess + .03) * size) : hi, at = [...Array(8)].map((_, q) => Math.floor(A + (B - A) * (first ? q / 7 : (q + 1) / 9)));
    const got = await Promise.all(at.map(x => siteAt(day, x))); at.forEach((x, q) => { if (got[q] && got[q] < code) lo = Math.max(lo, x); }); at.forEach((x, q) => { if (x > lo && (!got[q] || got[q] >= code)) hi = Math.min(hi, x); }); first = false;
  }
  const out = [], a = lo; let t = (await piece(day, a, Math.min(size - 1, hi + 45000))).text; if (a) t = t.slice(t.indexOf('\n') + 1);
  for (const l of t.split('\n')) { const f = fields(l); if (f[COL.site] === code && KEY[f[COL.p]] && /^[1-4]$/.test(f[f.length - 1]) && f[COL.v] !== '') out.push({ p: KEY[f[COL.p]], v: +f[COL.v], end: Date.parse(f[COL.t1].replace(/\//g, '-').replace(' ', 'T') + 'Z') }); }
  return out;
}
/* Dernière mesure de chaque polluant à la station de fond la plus proche : { pm2_5: { v, end, name, km }, ... } ou null */
export async function measured(lat, lon) {
  const all = await stations(), near = all.map((s, i) => ({ code: s[0], name: s[3], bg: s[4] === 'Fond', p: s[6].map(x => KEY[x]), km: km(lat, lon, s[1], s[2]), at: i / all.length })).filter(s => s.bg && s.km < 30).sort((a, b) => a.km - b.km);
  if (!near.length) return null;
  const now = Date.now(), day = o => new Date(now - o * 864e5).toISOString().slice(0, 10), got = {}, seen = new Set();
  for (let pass = 0; pass < 2; pass++) {
    const pick = new Set(); for (const p of Object.values(KEY)) if (!got[p]) { const s = near.find(s => s.p.includes(p) && !seen.has(s)); if (s) pick.add(s); }
    if (!pick.size) break;
    await Promise.all([...pick].map(async s => {
      seen.add(s); let r = await rows(day(0), s.code, s.at).catch(() => []);
      if (!r.length && new Date(now).getUTCHours() < 5) r = await rows(day(1), s.code, s.at).catch(() => []);
      for (const x of r) if (now - x.end < 6 * 36e5 && (!got[x.p] || (got[x.p].name === s.name ? x.end > got[x.p].end : s.km < got[x.p].km))) got[x.p] = { v: Math.max(0, x.v), end: x.end, name: s.name, km: s.km };
    }));
  }
  return Object.keys(got).length ? got : null;
}
