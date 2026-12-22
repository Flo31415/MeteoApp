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
const mk = a => a.map((mm, i) => ({ end: new Date(Date.UTC(2026, 0, 1, 14, 15 * (i + 1))).toISOString().slice(0, 16), mm, snow: false })), z = n => Array(n).fill(0), w = (n, v = .3) => Array(n).fill(v);
const T = (a, now = '2026-01-01T14:00') => { const r = M.rainText(mk(a), now); console.log(r.title, '|', r.sub); return r; };
a.equal(T(z(24)).title, 'Pas de pluie prévue dans les 6 prochaines heures');
let q = T([...w(4), ...z(20)]); a.equal(q.title, 'Pluie faible encore 1 h'); a.equal(q.sub, 'Arrêt vers 15 h');
q = T([...z(5), ...w(4, 1), ...z(6), ...w(9)], '2026-01-01T14:05'); a.equal(q.title, 'Pluie modérée dans 1 h 10'); a.equal(q.sub, 'De 15 h 15 à 16 h 15 environ, soit 1 h. Reprise vers 17 h 45');
a.equal(T(w(24)).title, 'Pluie faible pendant au moins 6 h');
a.equal(T([...w(2), 0, ...w(1), ...z(20)]).sub, 'Arrêt vers 15 h');
T([...w(2), 0, 0, ...w(2), ...z(18)]);
a.equal(M.aqi(25)[1], 'Correct');
const c1 = M.rainUrl(52, 13, 'DE').chain; a.equal(c1[0], 'dwd_icon_d2_15min');
a.equal(M.mergeRain({ minutely_15: { time: ['x'], precipitation: [.2] } }, c1)[0].mm, .2);
console.log('ok 2');
const fr = M.fuseRain(mk(w(24)), { at: Date.UTC(2026, 0, 1, 13), rates: [0, 0, 0, 4, 4, 4, 4] }, 3600);
a.equal(fr[0].mm, 0); a.equal(fr[3].m, 'radar'); a.equal(fr[3].mm, 1); a.equal(fr[4].mm, .3);
console.log('ok 3');
const jr = M.joinRain(mk(z(30)), [1, 2, 3].map(k => ({ end: Date.UTC(2026, 0, 1, 13, 5 + 15 * k), mm: .5 })), 3600);
a.equal(jr[0].end, '2026-01-01T14:20'); a.equal(jr[2].m, 'piaf'); a(jr[3].end >= '2026-01-01T15:00'); console.log('ok 4');

/* Le radar passe avant la prévision */
const O = (a, o) => { const r = M.rainText(mk(a), '2026-01-01T14:00', { at: '2026-01-01T13:55', here: 0, km: null, dir: 0, ...o }); console.log(r.title, '|', r.sub); return r.title; };
a.equal(O(z(24), {}), 'Pas de pluie prévue dans les 6 prochaines heures');
a.equal(O(z(24), { here: 1.2, km: 0 }), 'Pluie faible en ce moment');
a.equal(O(z(24), { km: 4.2, dir: 225 }), 'Pluie à 4 km');
a.equal(O([...w(3), ...z(21)], { km: 6 }), 'Pluie faible imminente');
a.equal(O([...w(3), ...z(21)], { here: .4, km: 0 }), 'Pluie faible encore 45 min');
a.equal(O([0, ...w(3), ...z(20)], { km: 3 }), 'Pluie faible dans 15 min');
a.equal(O(z(24), { here: 2, at: '2026-01-01T13:20' }), 'Pas de pluie prévue dans les 6 prochaines heures');
import('../app/src/main/assets/radar-core.js').then(C => {
  const f = (la, lo) => la > 45.05 && la < 45.09 && lo > 1.09 && lo < 1.15 ? 2 : 0, r = C.look(f, 45, 1, 0, .5);
  a.equal(r.here, 0); a(r.km > 8 && r.km < 11, r.km); a(r.dir > 40 && r.dir < 65, r.dir); a.equal(C.look(f, 45.07, 1.12, 0, .5).here, 2); a.equal(C.look(() => null, 45, 1, 0, .5), null); console.log('ok 5');
});

/* Pluie sur 15 jours */
const D15 = [...Array(15)].map((_, i) => new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10)), en = { time: D15 };
for (let m = 0; m < 11; m++) en['precipitation_sum' + (m ? '_member' + m : '')] = D15.map((_, i) => i === 3 ? m : i === 14 ? null : -.01);
const g = M.digest({ daily: en }); a.equal(g.time.length, 14); a.equal(g.mean[3], 5); a.equal(g.lo[3], 1); a.equal(g.hi[3], 9); a.equal(g.mean[0], 0); a.deepEqual(g.sum, [1, 9]);
const lr = M.longRain(D15.slice(0, 10).map((date, i) => ({ date, mm: i === 3 ? 12 : i === 8 ? 40 : 1 })), g);
a.equal(lr.rows.length, 14); a.equal(lr.rows[3].mm, 12); a.equal(lr.rows[3].hi, 12); a.equal(lr.rows[8].mm, 0); a(lr.rows[8].far && !lr.rows[5].far); a.equal(lr.mm, 17); a.equal(lr.rows[0].hi, null); a.equal(M.longRain([{ date: '2030-01-01', mm: 0 }], g), null);
const hs = M.hourSlots([{ time: '2026-01-01T14:00', mm: 4, code: 61 }, { time: '2026-01-01T15:00', mm: 4, code: 71 }], '2026-01-01T14:10'); a.equal(hs.length, 4); a.equal(hs[0].end, '2026-01-01T14:15'); a.equal(hs[0].mm, 1); a(hs[0].snow); console.log('ok 6');
