# Essai réel, avec réseau : l'appli est servie en HTTPS simulé comme sur Android.
import mimetypes, os, sys, json, time
from playwright.sync_api import sync_playwright
A = os.path.join(os.path.dirname(__file__), '../app/src/main/assets/'); O = 'probe/'; os.makedirs(O, exist_ok=True); log = open(O + 'report.txt', 'w')
def L(*a): print(*a, file=log, flush=True); print(*a, flush=True)
P = [('Bordeaux', 44.84, -.58, 'FR'), ('Tokyo', 35.68, 139.69, 'JP'), ('New York', 40.71, -74, 'US'), ('Sao Paulo', -23.55, -46.63, 'BR'), ('Nairobi', -1.29, 36.82, 'KE'), ('Sydney', -33.87, 151.2, 'AU'), ('Mumbai', 19.07, 72.88, 'IN'), ('Suva', -18.14, 178.44, 'FJ'), ('Biarritz', 43.48, -1.55, 'FR'), ('Reykjavik', 64.15, -21.94, 'IS'), ('Zurich', 47.37, 8.54, 'CH')]
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    for n, (name, la, lo, cc) in enumerate(P):
        try:
            c = b.new_context(viewport={'width': 390, 'height': 800}, device_scale_factor=1, locale='fr-FR', timezone_id='Europe/Paris'); g = c.new_page(); er = []; rq = []; g.on('response', lambda r: rq.append([r.url[:70], r.status, (r.text()[:200] if r.status >= 400 else '')]) if 'open-meteo' in r.url else None); g.on('requestfailed', lambda r: rq.append([r.url[:70], r.failure]) if 'open-meteo' in r.url else None)
            g.on('pageerror', lambda e: er.append(str(e)[:200])); g.on('console', lambda m: m.type == 'error' and er.append(m.text[:200]))
            size = [0]; g.on('response', lambda r: size.__setitem__(0, size[0] + int(r.headers.get('content-length') or 0)) if 'amazonaws' in r.url and r.status == 206 else None)
            def srv(r):
                f = A + r.request.url.split('.net/')[1]; t = 'text/javascript' if f.endswith('js') else 'application/wasm' if f.endswith('wasm') else mimetypes.guess_type(f)[0]
                r.fulfill(path=f, content_type=t) if os.path.exists(f) else r.fulfill(status=404)
            c.route('https://appassets.androidplatform.net/**', srv)
            g.add_init_script("window.AndroidApp={isDark:()=>%s,setBars(){},takeOld:()=>'',locate:()=>setTimeout(()=>onLocation(%s,%s,'%s','%s'),20)}" % ('true' if n % 2 else 'false', la, lo, name, cc))
            g.goto('https://appassets.androidplatform.net/index.html'); g.wait_for_selector('#view:not([hidden])', timeout=40000)
            L(f'## {name}', g.inner_text('#model'), '|', g.inner_text('#rain b')); g.wait_for_timeout(9000); L('  avec radar :', g.inner_text('#rain b'), g.evaluate("data.rain&&data.rain.filter(s=>s.m==='radar').map(s=>+s.mm.toFixed(2))")); g.click('[data-radar]')
            g.wait_for_function("window.radarState&&radarState().steps[radarState().cur]?.[2]", timeout=60000); g.wait_for_timeout(2500)
            s = g.evaluate('radarState()'); L('  étapes', {k: sum(x[0] == k for x in s['steps']) for k in ('radar', 'flow', 'model')}, s['region'], g.inner_text('#rnote')); g.screenshot(path=f'{O}{n}_now.png')
            for tag, kind, last in (('flow', 'flow', 1), ('model', 'model', 0), ('late', 'model', 1)):
                I = [i for i, x in enumerate(s['steps']) if x[0] == kind]
                if not I: continue
                i = I[-1] if last else I[0]; t = time.time(); g.evaluate(f"(()=>{{$('rpos').value={i};$('rpos').dispatchEvent(new Event('input'))}})()")
                g.wait_for_function(f"radarState().cur==={i}&&radarState().steps[{i}][2]", timeout=60000); g.wait_for_timeout(1200)
                L('  ', tag, g.inner_text('#rtime'), '|', g.inner_text('#rkind'), f'{time.time()-t:.1f}s', f'{size[0]/1e6:.1f} Mo'); g.screenshot(path=f'{O}{n}_{tag}.png')
            if n == 0:
                g.click('#rplay'); g.wait_for_timeout(5000); L('  lecture', g.evaluate('radarState().cur')); g.evaluate('goBack()')
                g.click('[data-radar]'); g.wait_for_timeout(6000); L('  réouverture', g.inner_text('#rkind')); g.mouse.move(200, 400); g.mouse.wheel(0, 900); g.wait_for_timeout(7000); L('  dézoom', g.evaluate('radarState().region'), g.inner_text('#rkind')); g.screenshot(path=f'{O}{n}_zoom.png')
            L('  erreurs', er[:4])
        except Exception as e: L('  ÉCHEC', name, str(e)[:300], er[:4], g.inner_text('#msg'), rq); g.screenshot(path=f'{O}{n}_echec.png')
        c.close()
