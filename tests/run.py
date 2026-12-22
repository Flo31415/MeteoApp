import json, os, re, urllib.request, urllib.error, time
os.makedirs('probe', exist_ok=True); out = []; L = lambda *a: out.append(' '.join(map(str, a)))
def get(u, h={}, n=None, m='GET'):
    t = time.time()
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers={'Origin': 'https://appassets.androidplatform.net', 'User-Agent': 'meteo-test', **h}, method=m), timeout=60); return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read(n) if n else r.read(), round(time.time() - t, 1)
    except urllib.error.HTTPError as e: return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()[:300], 0
    except Exception as e: return 0, {}, repr(e)[:200].encode(), 0
H = lambda h: {k: h.get(k) for k in ('content-type', 'content-length', 'content-encoding', 'content-range', 'access-control-allow-origin', 'last-modified') if h.get(k)}

s, h, b, t = get('https://www.data.gouv.fr/api/1/datasets/prevair-previsions-de-la-qualite-de-lair-pour-la-france-air-quality-forecasts-for-france/'); j = json.loads(b); L('api', H(h), len(b), t)
nc = [r for r in j['resources'] if not r['title'].endswith('.jpg')]
for r in nc: L('R', r['title'], r['format'], r.get('filesize'), r['id'], r['last_modified'][:16])
for r in nc:
    if re.search(r'(PM2|PM25|NO2|O3|PM10).*D\+0', r['title']):
        s, h, b, t = get(r['url'], {'Accept-Encoding': 'gzip'}); L(' ->', r['title'], s, H(h), len(b), t, b[:8]); open('probe/' + re.sub(r'[^\w.]', '_', r['title']), 'wb').write(b)
B = 'https://files.data.gouv.fr/ineris/lcsqa/concentrations-de-polluants-atmospheriques-reglementes/temps-reel/'
for u in (B, B + '2026/'):
    s, h, b, t = get(u); L('DIR', s, H(h), re.findall(r'href="([^"]+)"', b.decode())[-6:], re.sub(r'<[^>]+>|\s+', ' ', b.decode())[-300:])
for u in (B + '2026/FR_E2_2026-12-22.csv', 'https://files.data.gouv.fr/lcsqa/concentrations-de-polluants-atmospheriques-reglementes/temps-reel/2026/FR_E2_2026-12-22.csv'):
    s, h, b, t = get(u, {'Accept-Encoding': 'gzip'}); L('E2', s, H(h), len(b), t, b[:700])
    if s == 200:
        d = __import__('gzip').decompress(b) if b[:2] == b'\x1f\x8b' else b; open('probe/e2.csv', 'wb').write(d); s, h, b, t = get(u, {'Range': 'bytes=-1500'}); L('range', s, H(h), b[-700:].decode('utf8', 'replace')); break
open('probe/report.txt', 'w').write('\n'.join(out))
