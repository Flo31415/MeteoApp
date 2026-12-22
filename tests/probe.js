// Vérifie en réel ce que chaque modèle renvoie, lieu par lieu.
const M = require('../app/src/main/assets/models.js'), fs = require('fs');
const P = [['Bordeaux',44.84,-.58,'FR'],['Ajaccio',41.92,8.74,'FR'],['Madrid',40.4,-3.7,'ES'],['Lisbonne',38.72,-9.14,'PT'],['Zurich',47.37,8.54,'CH'],['Berlin',52.52,13.4,'DE'],['Vienne',48.2,16.37,'AT'],['Prague',50.08,14.43,'CZ'],['Varsovie',52.23,21,'PL'],['Londres',51.5,-.12,'GB'],['Dublin',53.35,-6.26,'IE'],['Amsterdam',52.37,4.9,'NL'],['Copenhague',55.68,12.57,'DK'],['Reykjavik',64.15,-21.94,'IS'],['Oslo',59.91,10.75,'NO'],['Helsinki',60.17,24.94,'FI'],['Rome',41.9,12.5,'IT'],['New York',40.71,-74,'US'],['Honolulu',21.3,-157.86,'US'],['Montreal',45.5,-73.57,'CA'],['Tokyo',35.68,139.69,'JP'],['Athenes',37.98,23.73,'GR'],['Sydney',-33.87,151.2,'AU'],['Fort-de-France',14.6,-61.07,'MQ']];
(async () => {
  let out = ''; fs.mkdirSync('probe', { recursive: true });
  for (const [n, la, lo, cc] of P) {
    const c = M.chainFor(la, lo, cc), r = await fetch(M.forecastUrl(la, lo, c), { headers: { Origin: 'null' } }), j = await r.json();
    out += `\n## ${n} ${r.status} cors=${r.headers.get('access-control-allow-origin')} ${j.reason || ''}\n`;
    if (!r.ok) continue;
    fs.writeFileSync(`probe/${n.replace(/ /g, '_')}.json`, JSON.stringify(j));
    for (const m of c) out += `  ${m}: ` + M.HOURLY.map(v => { const a = j.hourly[v + '_' + m] || []; return v.slice(0, 9) + '=' + a.filter(x => x !== null).length; }).join(' ') + ` uv=${(j.daily['uv_index_max_' + m] || []).filter(x => x !== null).length}\n`;
    const f = M.mergeForecast(j, c);
    for (const k of ['mt', 'mw']) out += `  ${k}: ` + M.segments(f.hours, k).map(s => `${s.model} ${s.from}>${s.to}`).join(' | ') + '\n';
    out += '  ' + f.days.map(d => `${Math.round(d.max)}/${Math.round(d.min)} c${d.code} ${d.mm.toFixed(1)}mm uv${d.uv}`).join(', ') + '\n';
  }
  fs.writeFileSync('probe/report.txt', out); console.log(out);
})();
