import json, os, re, urllib.request, urllib.error, time
os.makedirs('probe', exist_ok=True); out = []; L = lambda *a: out.append(' '.join(map(str, a)))
def get(u, h={}, n=None, m='GET'):
    t = time.time()
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers={'Origin': 'https://appassets.androidplatform.net', 'User-Agent': 'meteo-test', **h}, method=m), timeout=60); return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read(n) if n else r.read(), round(time.time() - t, 1)
    except urllib.error.HTTPError as e: return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()[:300], 0
    except Exception as e: return 0, {}, repr(e)[:200].encode(), 0
H = lambda h: {k: h.get(k) for k in ('content-type', 'content-length', 'content-encoding', 'content-range', 'access-control-allow-origin', 'last-modified') if h.get(k)}
for d in ('prevair-previsions-de-la-qualite-de-lair-pour-la-france-air-quality-forecasts-for-france', '5b98b648634f415309d52a50'):
    s, h, b, t = get('https://www.data.gouv.fr/api/1/datasets/' + d + '/'); L('##', d[:40], s)
    if s != 200: L(b); continue
    j = json.loads(b); L(re.sub(r'\s+', ' ', j['description'])[:2500])
    for r in j['resources'][:14]: L('  R', r['title'][:70], '|', r['format'], r.get('filesize'), r['url'], r.get('last_modified', '')[:16])
    for r in j['resources'][:3]: s, h, b, t = get(r['latest'], n=600); L('   ->', s, H(h), b[:500])
S = 'https://object.infra.data.gouv.fr/ineris-prod/'
for u in (S + '?list-type=2&prefix=&delimiter=/&max-keys=50', S + '?list-type=2&prefix=prevair/&max-keys=60', S + '?list-type=2&prefix=lcsqa/concentrations-de-polluants-atmospheriques-reglementes/temps-reel/2026/FR_E2_2026-12-2&max-keys=20'):
    s, h, b, t = get(u); L('S3', s, H(h), re.findall(r'<Key>([^<]+)</Key>.*?<LastModified>([^<]+)</LastModified>.*?<Size>(\d+)', b.decode('utf8', 'replace'))[:60], re.findall(r'<Prefix>([^<]+)', b.decode('utf8', 'replace'))[:20], b[:200])
u = S + 'lcsqa/concentrations-de-polluants-atmospheriques-reglementes/temps-reel/2026/FR_E2_2026-12-22.csv'
s, h, b, t = get(u, {'Accept-Encoding': 'gzip'}); L('E2', s, H(h), len(b), t)
if s == 200:
    open('probe/e2.csv', 'wb').write(b)
s, h, b, t = get(u, {'Range': 'bytes=0-999'}); L('E2 range', s, H(h), b[:900])
open('probe/report.txt', 'w').write('\n'.join(out))
