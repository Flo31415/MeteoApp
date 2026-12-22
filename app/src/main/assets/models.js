/* Choix des modèles météo selon le lieu, et fusion heure par heure.
   Chaque liste va du modèle le plus fin au plus large. Un modèle qui ne couvre pas
   le lieu ou l'échéance renvoie null : on passe alors au suivant. */
const MODELS = {
  meteofrance_arome_france_hd: ['AROME HD', 'Météo-France', '1,5 km'],
  meteofrance_arome_france: ['AROME', 'Météo-France', '2,5 km'],
  meteofrance_arpege_europe: ['ARPEGE', 'Météo-France', '11 km'],
  ecmwf_ifs: ['IFS', 'ECMWF, centre européen', '9 km'],
  dwd_icon_d2: ['ICON-D2', 'DWD, Allemagne', '2 km'],
  dwd_icon_eu: ['ICON-EU', 'DWD, Allemagne', '7 km'],
  meteoswiss_icon_ch1: ['ICON-CH1', 'MétéoSuisse', '1 km'],
  meteoswiss_icon_ch2: ['ICON-CH2', 'MétéoSuisse', '2 km'],
  geosphere_claef_austria: ['C-LAEF', 'GeoSphere, Autriche', '1 km'],
  chmi_aladin_cz_1km: ['ALADIN CZ', 'CHMI, Tchéquie', '1 km'],
  chmi_aladin_central_europe_2km: ['ALADIN', 'CHMI, Tchéquie', '2,3 km'],
  ukmo_uk_deterministic_2km: ['UKV', 'Met Office, Royaume-Uni', '2 km'],
  ukmo_global_deterministic_10km: ['UM Global', 'Met Office, Royaume-Uni', '10 km'],
  knmi_harmonie_arome_netherlands: ['HARMONIE NL', 'KNMI, Pays-Bas', '2 km'],
  dmi_harmonie_arome_europe: ['HARMONIE', 'DMI, Danemark', '2 km'],
  metno_nordic: ['Nordic', 'MET Norway', '1 km'],
  italia_meteo_arpae_icon_2i: ['ICON-2I', 'ItaliaMeteo', '2 km'],
  ncep_hrrr_conus: ['HRRR', 'NOAA, États-Unis', '3 km'],
  gem_hrdps_continental: ['HRDPS', 'Environnement Canada', '2,5 km'],
  gem_regional: ['RDPS', 'Environnement Canada', '10 km'],
  jma_msm: ['MSM', 'JMA, Japon', '5 km'],
  best_match: ['Mélange Open-Meteo', 'plusieurs services', 'variable']
};
const FR = ['meteofrance_arome_france_hd', 'meteofrance_arome_france', 'meteofrance_arpege_europe'];
const CHAINS = [
  ['FR MC AD BE LU ES PT', FR],
  ['CH LI', ['meteoswiss_icon_ch1', 'meteoswiss_icon_ch2']],
  ['DE', ['dwd_icon_d2', 'dwd_icon_eu']],
  ['AT', ['geosphere_claef_austria', 'dwd_icon_d2', 'dwd_icon_eu']],
  ['CZ', ['chmi_aladin_cz_1km', 'chmi_aladin_central_europe_2km', 'dwd_icon_eu']],
  ['PL SK HU SI HR', ['dwd_icon_d2', 'chmi_aladin_central_europe_2km', 'dwd_icon_eu']],
  ['GB IE IM JE GG', ['ukmo_uk_deterministic_2km', 'ukmo_global_deterministic_10km']],
  ['NL', ['knmi_harmonie_arome_netherlands', 'dwd_icon_eu']],
  ['DK IS FO', ['dmi_harmonie_arome_europe']],
  ['NO SE FI', ['metno_nordic']],
  ['IT SM VA', ['italia_meteo_arpae_icon_2i', 'dwd_icon_eu']],
  ['US', ['ncep_hrrr_conus']],
  ['CA', ['gem_hrdps_continental', 'gem_regional']],
  ['JP', ['jma_msm']],
  ['EE LV LT BY UA MD RO BG GR AL MK RS BA ME XK CY MT TR', ['dwd_icon_eu']]
];
/* Sans code pays (géocodeur du téléphone indisponible), cadres approximatifs : S, O, N, E */
const BOXES = [
  ['CH', 45.9, 6.1, 47.7, 10.4], ['FR', 42.3, -5, 51.1, 8.1], ['FR', 41.3, 8.5, 43.1, 9.6], ['GB', 49.9, -10.6, 60.9, 1.8],
  ['NL', 51.4, 3.3, 53.6, 7.1], ['CZ', 48.7, 12.6, 50.9, 18.6], ['DE', 47.3, 6, 55, 15], ['AT', 46.4, 9.6, 49, 17.1],
  ['IT', 36.6, 6.6, 47, 18.5], ['ES', 36, -9.5, 43.7, 4.3], ['DK', 54.5, 8, 57.8, 12.7], ['NO', 55.3, 4.5, 71.2, 31],
  ['JP', 30, 129, 45.6, 146], ['US', 25, -124.5, 49, -67], ['CA', 49, -140, 70, -52], ['RO', 34, -10, 71, 42]
];
function countryOf(lat, lon, cc) {
  if (cc) return cc.toUpperCase();
  const b = BOXES.find(b => lat >= b[1] && lon >= b[2] && lat <= b[3] && lon <= b[4]); return b ? b[0] : '';
}
function chainFor(lat, lon, cc) {
  cc = countryOf(lat, lon, cc);
  const c = CHAINS.find(c => c[0].split(' ').includes(cc));
  return [...(c ? c[1] : []), 'ecmwf_ifs', 'best_match'];
}
const HOURLY = ['temperature_2m', 'apparent_temperature', 'relative_humidity_2m', 'precipitation', 'precipitation_probability', 'weather_code', 'wind_speed_10m', 'wind_gusts_10m', 'wind_direction_10m', 'pressure_msl', 'is_day'];
const DAILY = ['sunrise', 'sunset', 'uv_index_max'];
function forecastUrl(lat, lon, chain) {
  return 'https://api.open-meteo.com/v1/forecast?latitude=' + (+lat).toFixed(4) + '&longitude=' + (+lon).toFixed(4) +
    '&hourly=' + HOURLY + '&daily=' + DAILY + '&timezone=auto&forecast_days=10&models=' + chain;
}
/* Rend { hours: [...], days: [...], offset } avec, pour chaque heure, le modèle retenu. */
function mergeForecast(j, chain) {
  const get = (block, v, m, i) => { const a = block[v + '_' + m] || (chain.length === 1 ? block[v] : null); const x = a ? a[i] : null; return x === undefined ? null : x; };
  const H = j.hourly, n = H.time.length;
  const first = (i, ...vars) => chain.find(m => vars.every(v => get(H, v, m, i) !== null));
  const pick = (v, i) => { const m = first(i, v); return m ? get(H, v, m, i) : null; };
  const hours = [];
  for (let i = 0; i < n; i++) {
    const mt = first(i, 'temperature_2m'); if (!mt) continue;
    const mw = first(i, 'weather_code', 'precipitation') || first(i, 'weather_code'), mv = first(i, 'wind_speed_10m', 'wind_direction_10m');
    const t = get(H, 'temperature_2m', mt, i), ma = first(i, 'apparent_temperature', 'temperature_2m');
    hours.push({
      time: H.time[i], t, mt, mw,
      // Le ressenti garde l'écart calculé par son propre modèle.
      feels: ma ? t + get(H, 'apparent_temperature', ma, i) - get(H, 'temperature_2m', ma, i) : t,
      hum: pick('relative_humidity_2m', i),
      code: mw ? get(H, 'weather_code', mw, i) : 3, mm: (mw && get(H, 'precipitation', mw, i)) || 0,
      prob: pick('precipitation_probability', i),
      wind: mv ? get(H, 'wind_speed_10m', mv, i) : null, dir: mv ? get(H, 'wind_direction_10m', mv, i) : null,
      gust: pick('wind_gusts_10m', i), hpa: pick('pressure_msl', i), day: pick('is_day', i) !== 0
    });
  }
  smoothJoins(hours);
  const D = j.daily, days = D.time.map((date, i) => {
    const h = hours.filter(x => x.time.startsWith(date)), p = v => { const m = chain.find(m => get(D, v, m, i) !== null); return m ? get(D, v, m, i) : null; };
    return { date, h, sunrise: p('sunrise'), sunset: p('sunset'), uv: p('uv_index_max'), ...summary(h) };
  }).filter(d => d.h.length >= 12 );
  return { hours, days, offset: j.utc_offset_seconds };
}
/* Fondu de 6 h au passage d'un modèle à l'autre, pour éviter une marche artificielle de température. */
function smoothJoins(h) {
  const raw = h.map(x => x.t);
  for (let i = 1; i < h.length; i++) if (h[i].mt !== h[i - 1].mt && i > 1) {
    const jump = (raw[i - 1] + (raw[i - 1] - raw[i - 2])) - raw[i];
    if (Math.abs(jump) > 6) continue;
    for (let k = 0; k < 6 && i + k < h.length; k++) { const d = jump * (1 - (k + 1) / 7); h[i + k].t += d; h[i + k].feels += d; }
  }
}
const isWet = c => c >= 51;
function summary(h) {
  if (!h.length) return {};
  const ts = h.map(x => x.t), light = h.filter(x => +x.time.slice(11, 13) >= 7 && +x.time.slice(11, 13) <= 21);
  const L = light.length ? light : h, mm = h.reduce((s, x) => s + x.mm, 0), wet = L.filter(x => isWet(x.code));
  const storm = L.filter(x => x.code >= 95), probs = h.map(x => x.prob).filter(x => x !== null);
  const mode = a => { const n = {}; a.forEach(x => n[x.code] = (n[x.code] || 0) + 1); return +Object.keys(n).sort((x, y) => n[y] - n[x] || y - x)[0]; };
  let code;
  if (storm.length) code = 95;
  else if (wet.length >= 3 || (wet.length && mm >= 1)) code = mode(wet);
  else { const dry = L.filter(x => !isWet(x.code)); code = dry.length ? mode(dry) : mode(L); }
  return { max: Math.max(...ts), min: Math.min(...ts), code, mm, prob: probs.length ? Math.max(...probs) : null };
}
/* Suite des modèles réellement utilisés : [{model, from, to}] */
function segments(hours, key) {
  const out = [];
  for (const h of hours) { const l = out[out.length - 1]; if (l && l.model === h[key]) l.to = h.time; else out.push({ model: h[key], from: h.time, to: h.time }); }
  return out;
}

/* ---- Pluie sur 15 jours : les 51 scénarios du centre européen ---- */
const longUrl = (lat, lon) => 'https://ensemble-api.open-meteo.com/v1/ensemble?latitude=' + (+lat).toFixed(4) + '&longitude=' + (+lon).toFixed(4) + '&daily=precipitation_sum&timezone=auto&forecast_days=15&models=ecmwf_ifs025';
/* Garde l'essentiel : { time, mean, lo, hi, wet, sums } ; lo et hi encadrent 8 scénarios sur 10, wet = part des scénarios avec au moins 1 mm. */
function digest(j) {
  const D = j.daily, ks = Object.keys(D).filter(k => k !== 'time'), q = (v, p) => { v = [...v].sort((a, b) => a - b); const x = p * (v.length - 1), i = Math.floor(x); return v[i] + ((v[i + 1] ?? v[i]) - v[i]) * (x - i); }, o = { time: [], mean: [], lo: [], hi: [], wet: [], sum: null }, tot = ks.map(() => 0);
  D.time.forEach((t, i) => {
    const v = ks.map(k => D[k][i]); if (v.some(x => x === null)) return; const w = v.map(x => Math.max(0, x));
    if (o.time.length) w.forEach((x, k) => tot[k] += x); // le total des scénarios commence demain
    o.time.push(t); o.mean.push(w.reduce((a, b) => a + b, 0) / w.length); o.lo.push(q(w, .1)); o.hi.push(q(w, .9)); o.wet.push(w.filter(x => x >= 1).length / w.length);
  });
  if (o.time.length < 2) return null; o.sum = [q(tot, .1), q(tot, .9)]; return o;
}
const NEAR = 6; // au-delà, la moyenne des scénarios se trompe moins qu'une prévision unique
/* days : [{ date, mm }] à partir d'aujourd'hui (reste de la journée). Rend { rows: [{ date, mm, lo, hi, wet, far }], mm, lo, hi } ou null. */
function longRain(days, e) {
  if (!e) return null;
  const rows = [];
  for (let i = e.time.indexOf(days[0]?.date); i >= 0 && i < e.time.length; i++) {
    const n = rows.length, d = days.find(d => d.date === e.time[i]), far = n >= NEAR || !d, mm = far ? e.mean[i] : d.mm;
    rows.push({ date: e.time[i], mm, far, wet: n ? e.wet[i] : null, lo: n ? Math.min(mm, e.lo[i]) : null, hi: n ? Math.max(mm, e.hi[i]) : null });
  }
  if (rows.length < 5) return null;
  const mm = rows.reduce((s, r) => s + r.mm, 0), t = rows[0].mm; return { rows, mm, lo: Math.min(mm, t + e.sum[0]), hi: Math.max(mm, t + e.sum[1]) };
}
/* Quarts d'heure provisoires tirés de la prévision horaire, en attendant mieux. */
function hourSlots(hours, now) {
  const n = mins(now), out = [];
  for (const h of hours) { const e = mins(h.time); if (e <= n || e > n + 420) continue; for (let k = 3; k >= 0; k--) out.push({ end: new Date((e - k * 15) * 60000).toISOString().slice(0, 16), m: h.mw, mm: h.mm / 4, snow: (h.code >= 71 && h.code <= 77) || h.code === 85 || h.code === 86 }); }
  return out;
}

/* ---- Pluie au quart d'heure ---- */
const RAIN15 = { meteofrance_arome_france_hd_15min: 'AROME HD', dwd_icon_d2_15min: 'ICON-D2', ncep_hrrr_conus_15min: 'HRRR', best_match: 'Mélange Open-Meteo' };
function rainUrl(lat, lon, cc) {
  const d2 = ['DE', 'AT', 'CH', 'LI', 'CZ', 'PL', 'NL', 'DK'].includes((cc || '').toUpperCase()), m = Object.keys(RAIN15);
  if (d2) m.splice(0, 2, m[1], m[0]);
  return { chain: m, url: 'https://api.open-meteo.com/v1/forecast?latitude=' + (+lat).toFixed(4) + '&longitude=' + (+lon).toFixed(4) + '&minutely_15=precipitation,snowfall&forecast_minutely_15=36&timezone=auto&models=' + m };
}
/* Chaque valeur est le cumul du quart d'heure qui se termine à l'heure indiquée. Rend [{ end, mm, snow }]. */
function mergeRain(j, chain) {
  const B = j.minutely_15, out = [];
  // Quand un seul modèle couvre le lieu, le service omet son nom dans la clé.
  const get = (v, m, i) => { const a = B[v + '_' + m] || (m === 'best_match' ? B[v] : null), x = a ? a[i] : null; return x === undefined ? null : x; };
  B.time.forEach((end, i) => { const m = chain.find(m => get('precipitation', m, i) !== null); if (m) out.push({ end, m, mm: get('precipitation', m, i), snow: (get('snowfall', m, i) || 0) > 0 }); });
  return out;
}
/* Remplace la première heure du modèle par ce que donne le radar prolongé. */
function fuseRain(slots, rad, offset) {
  if (!slots || !rad) return slots;
  return slots.map(s => {
    const k = (Date.parse(s.end + 'Z') - offset * 1000 - 450000 - rad.at) / 600000; if (k < -.5 || k > 6) return s;
    const i = Math.max(0, Math.min(5, Math.floor(k))), f = Math.max(0, Math.min(1, k - i));
    return { ...s, m: 'radar', mm: (rad.rates[i] * (1 - f) + rad.rates[i + 1] * f) / 4 };
  });
}
/* PIAF pour les 3 premières heures, puis le modèle. pts : [{ end: ms, mm }] */
function joinRain(slots, pts, offset) {
  const loc = ms => new Date(ms + offset * 1000).toISOString().slice(0, 16), last = loc(pts[pts.length - 1].end), S = slots || [], H = mins(last);
  const snow = t => { const s = S.find(s => mins(s.end) >= t); return !!s && s.snow; };
  return [...pts.map(p => ({ end: loc(p.end), m: 'piaf', mm: p.mm, snow: snow(mins(loc(p.end))) })), ...S.filter(s => mins(s.end) - 15 >= H - 5)];
}
const mins = t => Date.parse(t.slice(0, 16) + 'Z') / 60000, clock = m => { const d = new Date(m * 60000), k = d.getUTCMinutes(); return d.getUTCHours() + ' h' + (k ? ' ' + String(k).padStart(2, '0') : ''); };
const span = m => { m = Math.max(5, Math.round(m / 5) * 5); return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h' + (m % 60 ? ' ' + String(m % 60).padStart(2, '0') : ''); };
const WET = .025; // mm par quart d'heure, soit 0,1 mm/h : le même seuil que la carte
const SIDE = ['au nord', 'au nord-est', "à l'est", 'au sud-est', 'au sud', 'au sud-ouest', "à l'ouest", 'au nord-ouest'];
const power = r => r < .5 ? ' très faible' : r < 2.5 ? ' faible' : r < 7.6 ? ' modérée' : ' forte';
/* now : heure locale du lieu, « AAAA-MM-JJTHH:MM ». obs : ce que voit le radar, { at (heure locale), here, km, dir }. Rend { title, sub, slots } ou null. */
function rainText(slots, now, obs) {
  const n = mins(now), S = (slots || []).filter(s => mins(s.end) > n).slice(0, 24); if (S.length < 4) return null;
  const runs = []; let r = null;
  S.forEach((s, i) => {
    const wet = s.mm >= WET || (r && S[i + 1] && S[i + 1].mm >= WET); // un seul quart d'heure sec ne coupe pas l'épisode
    if (!wet) { r = null; return; }
    if (!r) runs.push(r = { from: mins(s.end) - 15, i0: i, max: 0, snow: 0, n: 0 });
    r.to = mins(s.end); r.i1 = i; r.max = Math.max(r.max, s.mm * 4); r.snow += s.snow ? 1 : 0; r.n++;
  });
  const hours = Math.max(1, Math.round((mins(S[S.length - 1].end) - n) / 60)), kind = r => (r.snow > r.n / 2 ? 'Neige' : 'Pluie') + power(r.max);
  const last = S.length - 1, a = runs[0], b = runs[1];
  if (obs && n - mins(obs.at) < 25) {
    // Le radar passe avant la prévision : elle se trompe souvent de quelques kilomètres sur les averses.
    const rad = `radar de ${clock(mins(obs.at))}`, soon = a && a.from - n < 30, later = a && !soon ? ` Pluie prévue ensuite vers ${clock(a.from)}.` : '', what = S[0].snow ? 'Neige' : 'Pluie';
    if (obs.here >= .1 && !(a && a.i0 === 0)) return { title: `${what}${power(obs.here)} en ce moment`, sub: `Vue ici par le ${rad}. La prévision ne l'avait pas placée là : durée incertaine.` + (a ? ` Pluie prévue vers ${clock(a.from)}.` : ''), slots: S, wet: !!a };
    if (obs.here < .1 && a && a.i0 === 0) return { title: `${kind(a)} imminente`, sub: `Rien ici sur le ${rad}, mais de la ${kind(a).split(' ')[0].toLowerCase()} est prévue ` + (a.i1 === last ? `pendant au moins ${hours} h.` : `jusque vers ${clock(a.to)}.`), slots: S, wet: true };
    if (obs.here < .1 && !soon && obs.km !== null) return { title: `${what} à ${Math.max(1, Math.round(obs.km))} km`, sub: `${SIDE[Math.round(obs.dir / 45) % 8].replace(/^./, c => c.toUpperCase())}, sur le ${rad}. La prévision ne la voit pas passer ici, mais une averse reste possible.${later}`, slots: S, wet: !!a };
  }
  if (!a) return { title: `Pas de pluie prévue dans les ${hours} prochaines heures`, sub: '', slots: S, wet: false };
  let title, sub;
  if (a.i0 === 0) {
    title = a.i1 === last ? `${kind(a)} pendant au moins ${hours} h` : `${kind(a)} encore ${span(a.to - n)}`;
    sub = a.i1 === last ? '' : `Arrêt vers ${clock(a.to)}` + (b ? `, puis reprise vers ${clock(b.from)}` : '');
  } else {
    title = `${kind(a)} dans ${span(a.from - n)}`;
    sub = `De ${clock(a.from)} ` + (a.i1 === last ? `à au moins ${clock(a.to)}` : `à ${clock(a.to)} environ, soit ${span(a.to - a.from)}`) + (b ? `. Reprise vers ${clock(b.from)}` : '');
  }
  return { title, sub, slots: S, wet: true };
}

/* ---- Qualité de l'air (CAMS, indice européen) ---- */
const POLLEN = { alder_pollen: 'aulne', birch_pollen: 'bouleau', grass_pollen: 'graminées', mugwort_pollen: 'armoise', olive_pollen: 'olivier', ragweed_pollen: 'ambroisie' };
const airUrl = (lat, lon) => 'https://air-quality-api.open-meteo.com/v1/air-quality?latitude=' + (+lat).toFixed(4) + '&longitude=' + (+lon).toFixed(4) + '&hourly=european_aqi,pm2_5,pm10,nitrogen_dioxide,ozone,' + Object.keys(POLLEN) + '&timezone=auto&forecast_days=4';
const AQI = [[20, 'Bon', '#2FA89A'], [40, 'Correct', '#63B25A'], [60, 'Modéré', '#E3B81F'], [80, 'Mauvais', '#EE7B3A'], [100, 'Très mauvais', '#D6405B'], [1e9, 'Extrêmement mauvais', '#8E3A9D']];
const aqi = v => AQI.find(a => v <= a[0]);
if (typeof module !== 'undefined') module.exports = { MODELS, CHAINS, chainFor, forecastUrl, mergeForecast, segments, summary, HOURLY, rainUrl, mergeRain, rainText, fuseRain, joinRain, longUrl, digest, longRain, hourSlots, airUrl, aqi, RAIN15 };
