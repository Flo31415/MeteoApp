/* Choix des modèles météo selon le lieu, et fusion heure par heure.
   Chaque liste va du modèle le plus fin au plus large. Un modèle qui ne couvre pas
   le lieu ou l'échéance renvoie null : on passe alors au suivant. */
const MODELS = {
  meteofrance_arome_france_hd: ['AROME HD', 'Météo-France', '1,3 km'],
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
function chainFor(lat, lon, cc) {
  cc = (cc || '').toUpperCase();
  if (!cc) { const b = BOXES.find(b => lat >= b[1] && lon >= b[2] && lat <= b[3] && lon <= b[4]); cc = b ? b[0] : ''; }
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
if (typeof module !== 'undefined') module.exports = { MODELS, CHAINS, chainFor, forecastUrl, mergeForecast, segments, summary, HOURLY };
