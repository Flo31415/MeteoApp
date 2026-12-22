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

import gzip, zlib
now = D.datetime.utcnow() - D.timedelta(minutes=16); now -= D.timedelta(minutes=now.minute % 5, seconds=now.second); F = 'TOTAL_PRECIPITATION_RATE__GROUND_OR_WATER_SURFACE'
cid = lambda t: f"{F}___{t.strftime('%Y-%m-%dT%H.%M.%SZ')}_PT5M"; iso = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
box = '&subset=lat(42.5,46.5)&subset=long(-3.5,2.5)'; base = f'{P}/GetCoverage?service=WCS&version=2.0.1&coverageid={cid(now)}'
def one(n, q, ext=None, **k):
    r = get(base + q, **k); show(n, (r[0], {a: b for a, b in r[1].items() if a in ('content-type', 'content-encoding')}, r[2], r[3])); time.sleep(.5)
    if r[0] == 200 and ext: open('probe/' + ext, 'wb').write(r[2])
    return r
t = f'&subset=time({iso(now + D.timedelta(minutes=30))})'
one('tiff', t + box + '&format=image/tiff', 'a.tif'); one('tiff gzip', t + box + '&format=image/tiff', extra={'Accept-Encoding': 'gzip, deflate, br'})
one('tiff geotiff:compression', t + box + '&format=image/tiff&geotiff:compression=DEFLATE')
one('grib', t + box + '&format=application/wmo-grib', 'a.grib2'); one('grib entier', t + '&format=application/wmo-grib', 'full.grib2')
one('grib toutes échéances', box + '&format=application/wmo-grib', 'all.grib2')
one('grib plage', f'&subset=time({iso(now + D.timedelta(minutes=5))},{iso(now + D.timedelta(minutes=60))})' + box + '&format=application/wmo-grib')
one('netcdf', t + box + '&format=application/netcdf')
for m in (4, 9, 14, 19, 24):
    q = D.datetime.utcnow(); u = q.replace(minute=q.minute // 5 * 5, second=0, microsecond=0) - D.timedelta(minutes=m // 5 * 5)
    r = get(f'{P}/GetCoverage?service=WCS&version=2.0.1&coverageid={cid(u)}&subset=time({iso(u + D.timedelta(minutes=5))}){box}&format=application/wmo-grib'); L('dispo run', iso(u), 'à', iso(q), r[0], len(r[2]), r[3])
s0 = time.time(); c = 0
for k in range(1, 26):
    r = get(base + f'&subset=time({iso(now + D.timedelta(minutes=5*k))})' + box + '&format=application/wmo-grib'); c += r[0] == 200
    if r[0] != 200: L('refus', k, r[0], r[2][:200])
L('25 à la suite', c, 'ok', round(time.time() - s0, 1), 's')
open('probe/report.txt', 'w').write('\n'.join(out))
