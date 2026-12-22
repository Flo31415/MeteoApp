import os, urllib.request, urllib.error, time, re, datetime as D
os.makedirs('probe', exist_ok=True); out = []; K = os.environ['KEY'].strip()
def L(*a): out.append(' '.join(map(str, a)).replace(K, '[clé]'))
def get(u, m='GET', key=True, extra={}):
    assert re.match(r'https://(public-)?api\.meteofrance\.fr/', u)
    t = time.time(); h = {'accept': '*/*', 'Origin': 'https://appassets.androidplatform.net', **extra}
    if key: h['apikey'] = K
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers=h, method=m), timeout=90); s, h, b = r.status, r.headers, r.read()
    except urllib.error.HTTPError as e: s, h, b = e.code, e.headers, e.read()
    except Exception as e: s, h, b = 0, {}, repr(e)[:200].encode()
    return s, {k.lower(): v for k, v in dict(h).items()}, b, round(time.time() - t, 2)
def show(n, r, c=300):
    s, h, b, t = r; ty = h.get('content-type') or ''
    L(n, s, ty, len(b), f'{t}s', {k: v for k, v in h.items() if k.startswith('access-control') or 'limit' in k or k in ('content-disposition', 'content-encoding')}, b[:c].decode('utf8', 'replace') if any(x in ty for x in ('json', 'xml', 'text')) or s != 200 else '')
P = 'https://api.meteofrance.fr/pro/piaf/1.0/wcs/MF-NWP-HIGHRES-PIAF-001-FRANCE-WCS'; R = 'https://public-api.meteofrance.fr/public/DPRadar/v1/mosaiques/METROPOLE/observations'
pre = {'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'apikey'}
show('OPTIONS piaf', get(P + '/GetCapabilities?service=WCS&version=2.0.1&language=eng', 'OPTIONS', False, pre)); show('OPTIONS radar', get(R, 'OPTIONS', False, pre))
r = get(R); show('radar obs', r, 1200)
for o in ('LAME_D_EAU', 'REFLECTIVITE'): show(o, get(R + '/' + o), 1500); time.sleep(1)
for o, m in (('LAME_D_EAU', 500), ('LAME_D_EAU', 1000), ('REFLECTIVITE', 1000)):
    r = get(f'{R}/{o}/produit?maille={m}'); show(f'{o} {m}', r); time.sleep(1)
    if r[0] == 200: open(f'probe/{o}_{m}.bin', 'wb').write(r[2])
r = get(P + '/GetCapabilities?service=WCS&version=2.0.1&language=eng'); show('piaf caps', r, 200); x = r[2].decode('utf8', 'replace')
ids = re.findall(r'<wcs:CoverageId>([^<]+)', x); L(len(ids), sorted({re.sub(r'___.*?Z', '___RUN', i) for i in ids})); runs = sorted({m for i in ids for m in re.findall(r'___(\d{4}-\d\d-\d\dT\d\d\.\d\d\.\d\dZ)', i)}); L('runs', len(runs), runs[:2], runs[-3:], 'now', D.datetime.utcnow())
if ids:
    F = 'TOTAL_PRECIPITATION_RATE__GROUND_OR_WATER_SURFACE'; run = runs[-2]; t0 = D.datetime.strptime(run, '%Y-%m-%dT%H.%M.%SZ'); cid = f'{F}___{run}_PT5M'
    show('describe', get(f'{P}/DescribeCoverage?service=WCS&version=2.0.1&coverageid={cid}'), 2500)
    for k in (1, 6, 12, 24, 39):
        iso = (t0 + D.timedelta(minutes=5 * k)).strftime('%Y-%m-%dT%H:%M:%SZ')
        r = get(f'{P}/GetCoverage?service=WCS&version=2.0.1&coverageid={cid}&subset=time({iso})&subset=lat(41,51.5)&subset=long(-5.5,10)&format=image/tiff'); show(f'piaf +{k*5}', r)
        if r[0] == 200: open(f'probe/piaf_{k}.tif', 'wb').write(r[2])
    r = get(f'{P}/GetCoverage?service=WCS&version=2.0.1&coverageid={cid}&subset=time({iso})&subset=lat(43,46)&subset=long(-3,2)&format=image/tiff'); show('piaf petit', r)
open('probe/report.txt', 'w').write('\n'.join(out))
