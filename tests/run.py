import subprocess, json, os, re, io, time, csv, urllib.request
subprocess.run([__import__('sys').executable, '-m', 'pip', 'install', '-q', '--break-system-packages', 'xlrd==2.0.1', 'h5py', 'numpy']); __import__('site').main() if 0 else None; import sys, site, importlib; sys.path.append(site.getusersitepackages()); importlib.invalidate_caches()
import xlrd, h5py, numpy as np
os.makedirs('probe', exist_ok=True); out = []; L = lambda *a: out.append(' '.join(map(str, a)))

def get(u):
    for n in range(12):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'meteo-test'}), timeout=12 if 'open-meteo' in u else 90).read()
        except Exception as e: err = e; time.sleep(3)
    raise err
try:
    b = xlrd.open_workbook(file_contents=get('https://static.data.gouv.fr/resources/donnees-temps-reel-de-mesure-des-concentrations-de-polluants-atmospheriques-reglementes-1/20260825-125844/fr-2026-d-07082026-1.xls'))
    C = {}
    for s in b.sheets():
        hdr = [str(x) for x in s.row_values(0)]; L('feuille', s.name, s.nrows, hdr[:14])
        for r in range(1, s.nrows):
            v = s.row_values(r); code = next((m.group(0) for x in v for m in [re.search(r'\bFR\d{5}\b', str(x))] if m), None)
            la = [i for i, h in enumerate(hdr) if 'latitude' in h.lower()]; lo = [i for i, h in enumerate(hdr) if 'longitude' in h.lower()]
            if code and la and lo:
                try: C.setdefault(code, (float(v[la[0]]), float(v[lo[0]])))
                except Exception: pass
    L('stations', len(C), list(C.items())[:2])
    j = json.loads(get('https://www.data.gouv.fr/api/2/datasets/67f79b112ceb5b1df4c25a8b/resources/?page=1&page_size=50&q=prevision.20261222')); R = {r['title']: r['url'] for r in j['data']}
    PV = {}
    for p in ('PM25', 'PM10', 'NO2', 'O3'):
        for k in ('MOY', 'MAX'): h = h5py.File(io.BytesIO(get(next(u for t, u in R.items() if f'{k}J0.{p}' in t)))); PV[k, p] = h[f'{p}_kriging'][0]; lat, lon = h['lat'][:], h['lon'][:]
    d = {}
    y = time.strftime('%Y-%m-%d', time.gmtime())
    raw = get(f'https://files.data.gouv.fr/ineris/lcsqa/concentrations-de-polluants-atmospheriques-reglementes/temps-reel/{y[:4]}/FR_E2_{y}.csv').decode('utf-8-sig')
    for r in csv.DictReader(io.StringIO(raw), delimiter=';'):
        if r['validité'] == '1' and r['valeur'] and r['Polluant'] in ('PM2.5', 'PM10', 'NO2', 'O3') and r['code site'] in C: d.setdefault((r['code site'], r['Polluant'].replace('.', ''), r["type d'influence"], r["type d'implantation"], r['nom site']), {})[int(r['Date de début'][11:13])] = float(r['valeur'])
    S = sorted({k[0] for k in d if 41 < C[k[0]][0] < 51.5 and -5.4 < C[k[0]][1] < 10}); L('sites mesurés', len(S), 'séries', len(d))
    CA = {}
    for i in range(0, len(S), 80):
        q = S[i:i + 80]; a = json.loads(get('https://air-quality-api.open-meteo.com/v1/air-quality?latitude=' + ','.join('%.4f' % C[s][0] for s in q) + '&longitude=' + ','.join('%.4f' % C[s][1] for s in q) + f'&hourly=pm2_5,pm10,nitrogen_dioxide,ozone&start_date={y}&end_date={y}'))
        for s, x in zip(q, a if isinstance(a, list) else [a]): CA[s] = x['hourly']
        time.sleep(3)
    N = {'PM25': 'pm2_5', 'PM10': 'pm10', 'NO2': 'nitrogen_dioxide', 'O3': 'ozone'}
    for infl in ('Fond', 'Trafic'):
        for p in N:
            E = {k: [] for k in ('cams', 'moy', 'max', 'mix')}; B = {k: [] for k in E}; n = 0
            for (s, pp, inf, imp, nm), v in d.items():
                if pp != p or inf != infl or s not in CA or len(v) < 8: continue
                c = np.array([np.nan if x is None else x for x in CA[s][N[p]]], float)
                if np.isnan(c).any(): continue
                a, o = C[s]; i, k = np.abs(lat - a).argmin(), np.abs(lon - o).argmin(); m, M = PV['MOY', p][i, k], PV['MAX', p][i, k]
                if m <= 0: continue
                n += 1; f = np.clip(m / max(c.mean(), .5), .3, 3); g = np.clip(M / max(c.max(), .5), .3, 3); w = {'cams': c, 'moy': c * f, 'max': c * g, 'mix': c * (f * g) ** .5}
                h = sorted(v)
                for q in w: e = np.array([w[q][t] - v[t] for t in h]); E[q].append(np.abs(e).mean()); B[q].append(e.mean())
            if n: L(infl, p, 'n=', n, ' '.join(f'{q}: écart {np.mean(E[q]):.1f} biais {np.mean(B[q]):+.1f}' for q in E), 'mesure moy', round(np.mean([np.mean(list(v.values())) for k, v in d.items() if k[1] == p and k[2] == infl]), 1))
    for (s, p, inf, imp, nm), v in d.items():
        if s in CA and abs(C[s][0] - 44.84) < .15 and abs(C[s][1] + .58) < .2: a, o = C[s]; i, k = np.abs(lat - a).argmin(), np.abs(lon - o).argmin(); L('BDX', nm, inf, p, 'mesuré', [v.get(t) for t in range(6, 17, 2)], 'cams', CA[s][N[p]][6:17:2], 'PREVAIR moy/max', round(PV['MOY', p][i, k], 1), round(PV['MAX', p][i, k], 1))
except Exception as e:
    import traceback; L(traceback.format_exc()[-1500:])
open('probe/report.txt', 'w').write('\n'.join(out))
