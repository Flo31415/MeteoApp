const a = require('assert'), M = require('../app/src/main/assets/models.js');
for (const [, c] of M.CHAINS) for (const m of c) a(M.MODELS[m], m);
a.equal(M.chainFor(44.84, -0.58, '')[0], 'meteofrance_arome_france_hd');
a.equal(M.chainFor(51.5, -0.12, 'GB')[0], 'ukmo_uk_deterministic_2km');
a.equal(M.chainFor(-33.9, 151.2, 'AU')[0], 'ecmwf_ifs');
a.equal(M.chainFor(51.5, -0.12, '')[0].slice(0, 4), 'ukmo');
const time = [...Array(24)].map((_, i) => `2026-01-01T${String(i).padStart(2, 0)}:00`), H = { time };
for (const v of M.HOURLY) { H[v + '_A'] = time.map((_, i) => i < 10 ? 10 : null); H[v + '_B'] = time.map(() => 12); }
H.weather_code_A = time.map(() => null);
const r = M.mergeForecast({ hourly: H, daily: { time: ['2026-01-01'] }, utc_offset_seconds: 0 }, ['A', 'B']);
a.equal(r.hours[0].mt, 'A'); a.equal(r.hours[0].mw, 'B'); a.equal(r.hours[12].mt, 'B');
a(r.hours[10].t < 10.5 && r.hours[20].t === 12);
a.equal(M.segments(r.hours, 'mt').length, 2);
console.log('ok');
