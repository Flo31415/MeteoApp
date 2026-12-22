import time
# Essai réel : carte, zoom, mesures de l'air, suppression d'une ville. La clé vient de l'environnement et n'est jamais écrite.
import mimetypes, os, re, urllib.request
from playwright.sync_api import sync_playwright
A = os.path.join(os.path.dirname(__file__), '../app/src/main/assets/'); O = 'probe/'; os.makedirs(O, exist_ok=True); log = open(O + 'report.txt', 'w'); K = os.environ.get('KEY', '').strip()
def L(*a):
    s = ' '.join(map(str, a)); s = s.replace(K, '[clé]') if K else s; print(s, file=log, flush=True)
NEW = A
P = [('Bordeaux', 44.84, -.58, 'FR', 1), ('Bordeaux', 44.84, -.58, 'FR', 1), ('Lyon', 45.76, 4.84, 'FR', 1), ('Tokyo', 35.68, 139.69, 'JP', 0), ('Londres', 51.5, -.12, 'GB', 0)]
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    Q=[('Bordeaux',44.84,-.58,'FR',1),('Pau',43.3,-.37,'FR',1),('Lille',50.63,3.06,'FR',1),('Ajaccio',41.93,8.74,'FR',1),('Bordeaux',44.84,-.58,'FR',0),('Londres',51.5,-.12,'GB',0),('Tokyo',35.68,139.69,'JP',0)]
    for n, (name, la, lo, cc, k, old) in enumerate([q+(o,) for q in Q for o in (1,0)]):
        A = NEW if not old else os.path.join(os.path.dirname(__file__),'old/')
        c = b.new_context(viewport={'width': 390, 'height': 800}, locale='fr-FR', timezone_id='Europe/Paris', device_scale_factor=1.5, has_touch=True); g = c.new_page(); cdp = c.new_cdp_session(g); cdp.send('Network.enable'); cdp.send('Network.emulateNetworkConditions', dict(offline=False, latency=120, downloadThroughput=1000000, uploadThroughput=300000)); er = []; mf = [0, 0]
        g.on('pageerror', lambda e: er.append(str(e)[:200])); g.on('console', lambda m: m.type == 'error' and er.append(m.text[:160])); g.on('response', lambda r: mf.__setitem__(0, mf[0] + 1) if 'meteofrance.fr' in r.url and r.request.method == 'GET' else None)
        def srv(r):
            f = r.request.url.split('.net/')[1]
            if f.startswith('e2/'):
                try: x = urllib.request.urlopen(urllib.request.Request('https://files.data.gouv.fr/ineris/lcsqa/concentrations-de-polluants-atmospheriques-reglementes/temps-reel/' + f[3:].split('?')[0], headers={'Range': 'bytes=' + f.split('?b=')[1]}), timeout=15); return r.fulfill(status=200, body=x.read(), headers={'X-Total': x.headers['Content-Range'].split('/')[1], 'Content-Type': 'text/csv'})
                except Exception as e: L('e2', e); return r.fulfill(status=502)
            f = A + f; t = 'text/javascript' if f.endswith('js') else 'application/wasm' if f.endswith('wasm') else mimetypes.guess_type(f)[0]
            r.fulfill(path=f, content_type=t) if os.path.exists(f) else r.fulfill(status=404)
        c.route('https://appassets.androidplatform.net/**', srv)
        g.add_init_script(("localStorage.mfkey='%s';" % K if k else '') + "window.AndroidApp={isDark:()=>%s,setBars(){},takeOld:()=>'',locate:()=>setTimeout(()=>onLocation(%s,%s,'%s','%s'),20)}" % ('true' if n % 2 else 'false', la, lo, name, cc))
        try:
            t0=time.time(); g.goto('https://appassets.androidplatform.net/index.html'); T={}; seen=[]
            while time.time()-t0 < 32:
                st=g.evaluate("[document.querySelector('#rain b')?.textContent||'', document.querySelector('#rain p')?.textContent||'', !!data?.rainAt, !!data?.obs, document.getElementById('view').hidden]"); t=round(time.time()-t0,1)
                if not st[4]: T.setdefault('page',t)
                if st[0] and 'chargement' not in st[0]: T.setdefault('phrase',t)
                if st[3]: T.setdefault('radar',t)
                if st[2]: T.setdefault('fini',t)
                if (st[0],st[1]) != (seen[-1][1:] if seen else None): seen.append((t,st[0],st[1]))
                if 'fini' in T and t > T['fini']+3: break
                g.wait_for_timeout(100)
            L('##', name, 'clé' if k else 'sans clé', 'ANCIEN' if old else 'NOUVEAU', T); L('    ', ' >> '.join(f'{a}s {b} [{c[:60]}]' for a,b,c in seen))
            if not old:
                g.wait_for_timeout(1500); L('    ', g.inner_text('#long').replace('\n',' ')[:520]); L('     jours', g.inner_text('#days').replace('\n',' ')[:260])
                if n < 5: g.locator('#long').screenshot(path=f'{O}{n}_long.png'); g.screenshot(path=f'{O}{n}_page.png', full_page=True)
                if n == 1:
                    tp=lambda ty,x,y: cdp.send('Input.dispatchTouchEvent', dict(type=ty, touchPoints=[] if ty=='touchEnd' else [dict(x=x,y=y)]))
                    def drag(x0,y0,dx,dy):
                        tp('touchStart',x0,y0)
                        for i in range(1,11): tp('touchMove',x0+dx*i/10,y0+dy*i/10); g.wait_for_timeout(16)
                    at=lambda: g.evaluate('data.at'); g.evaluate('scrollTo(0,0)')
                    a=at(); drag(200,300,0,60); tp('touchEnd',0,0); g.wait_for_timeout(2500); L('     petit geste', at()==a)
                    drag(200,520,-150,20); tp('touchEnd',0,0); g.wait_for_timeout(1500); L('     geste horizontal sur les heures', at()==a, 'défilé', g.evaluate("$('hours').scrollLeft"))
                    g.evaluate('scrollTo(0,400)'); drag(200,300,0,200); tp('touchEnd',0,0); g.wait_for_timeout(1500); L('     depuis le milieu', at()==a, g.evaluate('scrollY')); g.evaluate('scrollTo(0,0)')
                    drag(200,250,0,230); g.screenshot(path=O+'tire.png'); tp('touchEnd',0,0); g.wait_for_timeout(300); g.screenshot(path=O+'tourne.png'); t1=time.time()
                    g.wait_for_function("!$('pull').classList.contains('spin')", timeout=20000); L('     tiré : actualisé', at()>a, round(time.time()-t1,1),'s', g.inner_text('#rain b'), g.evaluate("$('pull').style.transform"))
        except Exception as e: L('  ÉCHEC', str(e)[:300], ''); g.screenshot(path=f'{O}{n}_echec.png')
        L('  erreurs', er[:3]); c.close()
