import urllib.request, os, csv, io, json, time, re
os.makedirs('probe', exist_ok=True); out = []; L = lambda *a: out.append(' '.join(map(str, a)))
B = 'https://files.data.gouv.fr/ineris/lcsqa/concentrations-de-polluants-atmospheriques-reglementes/temps-reel/2026/FR_E2_2026-12-%02d.csv'
def seq(b):
    s = []; off = 0; last = None
    for ln in b.split(b'\n'):
        f = ln.split(b'";"')
        if len(f) > 12: k = (f[2], f[5], f[8], f[10]); 
        else: off += len(ln) + 1; continue
        if k != last: s.append((k, off)); last = k
        off += len(ln) + 1
    return s
S = {}
for d in (22, 21, 19):
    b = urllib.request.urlopen(B % d, timeout=120).read(); S[d] = seq(b); K = [k for k, _ in S[d]]
    L(d, len(b), 'séries', len(K), 'uniques', len(set(K)), 'orga', len({k[0] for k in K}), 'blocs orga', sum(1 for i in range(len(K)) if i == 0 or K[i][0] != K[i - 1][0]), 'blocs site', sum(1 for i in range(len(K)) if i == 0 or K[i][1] != K[i - 1][1]), 'sites', len({k[1] for k in K}))
    L('  ', [(k[0].decode()[:18], k[1].decode(), k[2].decode()) for k in K[:12]])
    if d == 22: open('probe/order.json', 'w').write(json.dumps([[x.decode() for x in k] + [o] for k, o in S[d]]))
a, c = [k for k, _ in S[22]], [k for k, _ in S[21]]; L('même ordre 22/21', a == c, len(set(a) & set(c)), sum(x == y for x, y in zip(a, c)))
i = [k for k in a if k in set(c)]; j = [k for k in c if k in set(a)]; L('ordre relatif identique', i == j, sum(x == y for x, y in zip(i, j)))
r = urllib.request.urlopen(urllib.request.Request(B % 22, headers={'Origin': 'https://x.y', 'Range': 'bytes=0-10'})); L(dict(r.headers))
open('probe/report.txt', 'w').write('\n'.join(out))
