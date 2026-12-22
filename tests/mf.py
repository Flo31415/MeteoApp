import os, urllib.request, urllib.error, time
os.makedirs('probe', exist_ok=True); out = []; K = {n: (os.environ.get(n) or '').strip() for n in ('METEOFRANCE_KEY', 'METEOFRANCE_RADAR_KEY', 'METEOFRANCE_PIAF_KEY')}
def L(*a):
    s = ' '.join(map(str, a))
    for v in K.values():
        if v: s = s.replace(v, '[clé]')
    out.append(s)
def get(u, k):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'apikey': k, 'accept': '*/*', 'Origin': 'https://appassets.androidplatform.net'}), timeout=60); return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e: return e.code, dict(e.headers), e.read()
    except Exception as e: return 0, {}, repr(e)[:200].encode()
B = 'https://public-api.meteofrance.fr/'
U = {'mosaiques': B + 'public/DPRadar/v1/mosaiques', 'metropole': B + 'public/DPRadar/v1/mosaiques/METROPOLE/observations',
 'refl500': B + 'public/DPRadar/v1/mosaiques/METROPOLE/observations/REFLECTIVITE/produit?maille=500', 'lame500': B + 'public/DPRadar/v1/mosaiques/METROPOLE/observations/LAME_D_EAU/produit?maille=500',
 'piaf': B + 'pro/piaf/1.0/wcs/MF-NWP-HIGHRES-PIAF-001-FRANCE-WCS/GetCapabilities?service=WCS&version=2.0.1&language=eng'}
for n, k in K.items():
    L('##', n, 'présente' if k else 'ABSENTE')
    if not k: continue
    for t, u in U.items():
        s, h, b = get(u, k); h = {a.lower(): c for a, c in h.items()}
        txt = b[:260].decode('utf-8', 'replace') if (h.get('content-type') or '').split(';')[0].split('/')[-1] in ('json', 'xml', 'plain', 'html') else b[:12].hex()
        L(' ', t, s, h.get('content-type'), len(b), 'cors=' + str(h.get('access-control-allow-origin')), h.get('content-disposition', ''), txt); time.sleep(1.3)
open('probe/report.txt', 'w').write('\n'.join(out))
