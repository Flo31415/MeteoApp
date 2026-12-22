import time
# Essai réel : carte, zoom, mesures de l'air, suppression d'une ville. La clé vient de l'environnement et n'est jamais écrite.
import mimetypes, os, re, urllib.request
from playwright.sync_api import sync_playwright
A = os.path.join(os.path.dirname(__file__), '../app/src/main/assets/'); O = 'probe/'; os.makedirs(O, exist_ok=True); log = open(O + 'report.txt', 'w'); K = os.environ.get('KEY', '').strip()
def L(*a):
    s = ' '.join(map(str, a)); s = s.replace(K, '[clé]') if K else s; print(s, file=log, flush=True)
P = [('Bordeaux', 44.84, -.58, 'FR', 1), ('Bordeaux', 44.84, -.58, 'FR', 1), ('Lyon', 45.76, 4.84, 'FR', 1), ('Tokyo', 35.68, 139.69, 'JP', 0), ('Londres', 51.5, -.12, 'GB', 0)]
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    for n, (name, la, lo, cc, k) in enumerate([('Bordeaux',44.84,-.58,'FR',1),('Bordeaux',44.84,-.58,'FR',0)]):
        c = b.new_context(viewport={'width': 390, 'height': 800}, locale='fr-FR', timezone_id='Europe/Paris', device_scale_factor=1.5); g = c.new_page(); er = []; mf = [0, 0]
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
            g.goto('https://appassets.androidplatform.net/index.html'); g.wait_for_selector('#view:not([hidden])', timeout=45000); g.wait_for_timeout(9000); L('## clé', k, 'Bordeaux :', g.inner_text('#rain').replace('\n', ' | '))
            if n == 0: pts = g.evaluate("""async()=>{const F=await import('./mf.js'),o=await F.radar(),w=[],d=[],s=[];for(let a=43;a<50;a+=.23)for(let b=-1;b<6.5;b+=.23){const q=await F.seen(a,b);if(!q)continue;(F.rain(o,a,b)>=.3?w:q.here<.1&&q.km<8&&q.km?d:q.km===null&&q.here===0?s:[]).push([a,b])}const p=(x,n)=>x.filter((_,i)=>i%Math.ceil(x.length/n)===0).map(z=>z);return [w.length,d.length,s.length,p(w,8),p(d,4),p(s,2)]}"""); L(pts[:3])
            for kind, ps in zip(('PLUIE', 'PROCHE', 'SEC'), pts[3:]):
                for m, (a, o) in enumerate(ps):
                    g.evaluate("([a,o])=>setPlace({name:'Test '+a.toFixed(2)+' '+o.toFixed(2),lat:a,lon:o,cc:'FR'})", [a, o])
                    t0 = time.time(); 
                    try: g.wait_for_function("data&&data.rainAt", timeout=30000)
                    except Exception: L('   délai')
                    t = time.time() - t0; g.wait_for_timeout(3500); L(f'   {kind} {a:.2f},{o:.2f} {t:.1f}s', g.inner_text('#rain b'), '|', g.evaluate("($('rain').querySelector('p')||{}).innerText||''"), g.evaluate("JSON.stringify(data.obs)"))
                    if m == 0:
                        g.screenshot(path=f'{O}{n}_{kind}.png'); g.click('[data-radar]'); g.wait_for_timeout(9000); g.screenshot(path=f'{O}{n}_{kind}_carte.png'); g.evaluate('goBack()')
        except Exception as e: L('  ÉCHEC', str(e)[:300], g.inner_text('#rkind')); g.screenshot(path=f'{O}{n}_echec.png')
        L('  erreurs', er[:3]); c.close()
