exec(open('tests/run.py').read().split('#MAIN')[0]) if False else None
import json, os, re, urllib.request, urllib.error, time
os.makedirs('probe', exist_ok=True); out = []; L = lambda *a: out.append(' '.join(map(str, a)))
def get(u, h={}):
    t = time.time()
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers={'Origin': 'https://appassets.androidplatform.net', 'User-Agent': 'meteo-test', **h}), timeout=60); return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read(), round(time.time() - t, 1)
    except urllib.error.HTTPError as e: return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()[:300], 0
H = lambda h: {k: h.get(k) for k in ('content-type', 'content-length', 'content-range', 'accept-ranges', 'access-control-allow-origin', 'access-control-allow-headers') if h.get(k)}
D = 'prevair-previsions-de-la-qualite-de-lair-pour-la-france-air-quality-forecasts-for-france'
s, h, b, t = get(f'https://www.data.gouv.fr/api/1/datasets/{D}/', {'X-Fields': 'id'}); i = json.loads(b)['id']; L(i, len(b), t)
s, h, b, t = get(f'https://www.data.gouv.fr/api/1/datasets/{D}/', {'X-Fields': 'resources{title,url}'}); L('X-Fields', len(b), t)
for q in (f'?page=1&page_size=50&q=prevision.20261222', '?page=1&page_size=50&type=main&q=PREVAIR.prevision.20261222'):
    s, h, b, t = get(f'https://www.data.gouv.fr/api/2/datasets/{i}/resources/{q}'); L('v2', s, H(h), len(b), t)
    if s == 200: j = json.loads(b); L(j.get('total'), [r['title'] for r in j['data']][:60])
R = {r['title']: r['url'] for r in j['data']}
for n in ('MAXJ0.PM25', 'MOYJ0.PM25', 'MAXJ1.NO2', 'MAXJ0.O3'):
    u = next((v for k, v in R.items() if n in k), None); L(n, u)
    if not u: continue
    s, h, b, t = get(u, {'Range': 'bytes=0-4095'}); L('  range', s, H(h), len(b), t, b[:4])
    s, h, b, t = get(u); open(f'probe/{n}.nc', 'wb').write(b); L('  complet', len(b), t)
req = urllib.request.Request(u, method='OPTIONS', headers={'Origin': 'https://x.y', 'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'range'}); 
try: r = urllib.request.urlopen(req); L('OPTIONS', r.status, dict(r.headers))
except Exception as e: L('OPTIONS', e)
open('probe/report.txt', 'w').write('\n'.join(out))
