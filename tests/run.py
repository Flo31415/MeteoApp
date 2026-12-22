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

    y = time.strftime('%Y-%m-%d', time.gmtime(time.time() - 86400)); P = {'PM2.5': 'pm2_5', 'PM10': 'pm10', 'NO2': 'nitrogen_dioxide', 'O3': 'ozone'}
    raw = get(f'https://files.data.gouv.fr/ineris/lcsqa/concentrations-de-polluants-atmospheriques-reglementes/temps-reel/{y[:4]}/FR_E2_{y}.csv').decode('utf-8-sig')
    d, M, order = {}, {}, []
    for r in csv.DictReader(io.StringIO(raw), delimiter=';'):
        s = r['code site']
        if not order or order[-1] != s: order.append(s)
        if s in C and r['Polluant'] in P:
            m = M.setdefault(s, {'n': r['nom site'], 'i': r["type d'influence"], 't': r["type d'implantation"], 'p': set()}); m['p'].add(r['Polluant'])
            if r['validité'] == '1' and r['valeur']: d.setdefault((s, r['Polluant']), {})[int(r['Date de début'][11:13])] = float(r['valeur'])
    L('trié', order == sorted(order), len(order)); 
    json.dump([[s, round(C[s][0], 4), round(C[s][1], 4), m['n'], m['i'], m['t'], sorted(m['p'])] for s, m in sorted(M.items())], open('probe/stations.json', 'w'), ensure_ascii=False)
    S = sorted({k[0] for k in d if 41 < C[k[0]][0] < 51.5 and -5.4 < C[k[0]][1] < 10}); CA = {}
    for i in range(0, len(S), 80):
        q = S[i:i + 80]; a = json.loads(get('https://air-quality-api.open-meteo.com/v1/air-quality?latitude=' + ','.join('%.4f' % C[s][0] for s in q) + '&longitude=' + ','.join('%.4f' % C[s][1] for s in q) + f'&hourly=pm2_5,pm10,nitrogen_dioxide,ozone&start_date={y}&end_date={y}'))
        for s, x in zip(q, a): CA[s] = x['hourly']
        time.sleep(2)
    km = lambda a, b: 111.2 * ((C[a][0] - C[b][0]) ** 2 + ((C[a][1] - C[b][1]) * np.cos(np.radians(C[a][0]))) ** 2) ** .5
    for p in P:
        T = [s for s in S if (s, p) in d and M[s]['i'] == 'Fond' and M[s]['t'] in ('Urbaine', 'Périurbaine')]
        for lead in (0, 2, 6, 12):
            for D in (10, 25):
                E = {k: [] for k in ('cams', 'voisin', 'ratio', 'ajout', 'mi-ajout')}
                for s in T:
                    nb = sorted((km(s, o), o) for o in T if o != s); nb = [o for x, o in nb if x < D][:2]
                    if not nb: continue
                    for h in range(3, 24 - lead):
                        v = d[s, p].get(h + lead); cs = CA[s][P[p]][h + lead]
                        if v is None or cs is None: continue
                        z = [(np.mean([d[o, p][q] for q in range(h - 2, h + 1) if q in d[o, p]] or [np.nan]), np.mean([CA[o][P[p]][q] for q in range(h - 2, h + 1)]), d[o, p].get(h)) for o in nb]
                        z = [x for x in z if x[0] == x[0] and x[2] is not None]
                        if not z: continue
                        o, c, l = np.mean([x[0] for x in z]), np.mean([x[1] for x in z]), np.mean([x[2] for x in z])
                        E['cams'].append(abs(cs - v)); E['voisin'].append(abs(l - v)); E['ratio'].append(abs(cs * np.clip(o / max(c, 1), .3, 3) - v)); E['ajout'].append(abs(max(0, cs + o - c) - v)); E['mi-ajout'].append(abs(max(0, cs + .6 * (o - c)) - v))
                if E['cams']: L(p, f'+{lead}h <{D}km', 'n', len(E['cams']), ' '.join(f'{k} {np.mean(x):.2f}' for k, x in E.items()))
except Exception as e:
    import traceback; L(traceback.format_exc()[-1500:])
open('probe/report.txt', 'w').write('\n'.join(out))
