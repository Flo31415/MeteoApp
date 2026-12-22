# Essai réel de la version Météo-France. La clé vient de l'environnement et n'est jamais écrite.
import mimetypes, os, time
from playwright.sync_api import sync_playwright
A = os.path.join(os.path.dirname(__file__), '../app/src/main/assets/'); O = 'probe/'; os.makedirs(O, exist_ok=True); log = open(O + 'report.txt', 'w'); K = os.environ.get('KEY', '').strip()
def L(*a):
    s = ' '.join(map(str, a)); s = s.replace(K, '[clé]') if K else s; print(s, file=log, flush=True)
P = [('Bordeaux', 44.84, -.58, 'FR', 'ui'), ('Bordeaux', 44.84, -.58, 'FR', ''), ('Bordeaux', 44.84, -.58, 'FR', 'bad'), ('Biarritz', 43.48, -1.55, 'FR', 'k'), ('Lille', 50.63, 3.06, 'FR', 'k'), ('Ajaccio', 41.92, 8.74, 'FR', 'k'), ('Lyon', 45.76, 4.84, 'FR', 'k'), ('Londres', 51.5, -.12, 'GB', 'k'), ('New York', 40.71, -74, 'US', 'k')]
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    for n, (name, la, lo, cc, mode) in enumerate(P):
        c = b.new_context(viewport={'width': 390, 'height': 800}, locale='fr-FR', timezone_id='Europe/Paris'); g = c.new_page(); er = []; rq = [0, 0, {}]
        g.on('pageerror', lambda e: er.append(str(e)[:200])); g.on('console', lambda m: m.type == 'error' and er.append(m.text[:160]))
        def resp(r):
            if 'meteofrance.fr' in r.url and r.request.method == 'GET':
                rq[0] += 1; rq[2][r.status] = rq[2].get(r.status, 0) + 1
                try: rq[1] += len(r.body())
                except Exception: pass
        g.on('response', resp)
        def srv(r):
            f = A + r.request.url.split('.net/')[1]; t = 'text/javascript' if f.endswith('js') else 'application/wasm' if f.endswith('wasm') else mimetypes.guess_type(f)[0]
            r.fulfill(path=f, content_type=t) if os.path.exists(f) else r.fulfill(status=404)
        c.route('https://appassets.androidplatform.net/**', srv)
        key = K if mode == 'k' else 'aaaaaaaaaaaaaaa.bbbbbbbbbbbbbbbbbbb.cccccccccccccccc' if mode == 'bad' else ''
        g.add_init_script(("if(!localStorage.mfkey)localStorage.mfkey='%s';" % key if key else '') + "window.AndroidApp={isDark:()=>%s,setBars(){},takeOld:()=>'',locate:()=>setTimeout(()=>onLocation(%s,%s,'%s','%s'),20)}" % ('true' if n % 2 else 'false', la, lo, name, cc))
        try:
            g.goto('https://appassets.androidplatform.net/index.html'); g.wait_for_selector('#view:not([hidden])', timeout=40000); g.wait_for_timeout(9000)
            L(f'## {name} [{mode}]', g.inner_text('#rain').replace('\n', ' / ')[:140], g.evaluate("[...new Set((data.rain||[]).map(s=>s.m))].join()"), rq); g.click('[data-radar]')
            ok = "radarState&&radarState().steps[radarState().cur]?.[2]"
            g.wait_for_function('window.' + ok, timeout=60000)
            if mode == 'ui':
                g.wait_for_timeout(1000); L('  bouton', g.is_visible('#roffer')); g.screenshot(path=f'{O}{n}_sans.png'); g.click('#roffer'); g.wait_for_timeout(400); g.screenshot(path=f'{O}{n}_cle.png')
                g.fill('#kval', 'apikey: ' + K + '\n'); g.click('#ksave'); g.wait_for_selector('#radar:not([hidden])', timeout=40000); g.wait_for_timeout(1500); g.wait_for_function("radarState().steps.some(s=>s[0]==='piaf')&&radarState().steps[radarState().cur]?.[2]", timeout=60000)
            g.wait_for_timeout(2500); s = g.evaluate('radarState()'); L('  étapes', {k: sum(x[0] == k for x in s['steps']) for k in ('radar', 'mf500', 'flow', 'piaf', 'model')}, s['region'], '|', g.inner_text('#rtime'), g.inner_text('#rkind'), g.inner_text('#rnote')); g.screenshot(path=f'{O}{n}_now.png')
            for kind, last in (('piaf', 0), ('piaf', 1), ('model', 0)):
                I = [i for i, x in enumerate(s['steps']) if x[0] == kind]
                if not I: continue
                i = I[-1] if last else I[len(I) // 3] if kind == 'piaf' else I[0]; t = time.time(); g.evaluate(f"(()=>{{$('rpos').value={i};$('rpos').dispatchEvent(new Event('input'))}})()")
                g.wait_for_function(f"radarState().cur==={i}&&radarState().steps[{i}][2]", timeout=60000); d = time.time() - t; g.wait_for_timeout(900); L('   ', kind, g.inner_text('#rtime'), '|', g.inner_text('#rkind'), f'{d:.1f}s'); g.screenshot(path=f'{O}{n}_{kind}{last}.png')
            if mode in ('ui', 'k') and n < 4:
                g.evaluate(f"(()=>{{$('rpos').value={[i for i, x in enumerate(s['steps']) if x[0] == 'mf500'][0]};$('rpos').dispatchEvent(new Event('input'))}})()"); g.wait_for_timeout(800); t = time.time(); g.click('#rplay'); g.wait_for_function(f"radarState().cur>=radarState().steps.length-1", timeout=90000); L('  lecture complète', f'{time.time()-t:.0f}s')
                g.mouse.move(200, 400); g.mouse.down(); g.mouse.move(60, 250, steps=6); g.mouse.up(); g.wait_for_timeout(7000); L('  déplacé', g.inner_text('#rkind')); g.mouse.wheel(0, 1500); g.wait_for_timeout(8000); s = g.evaluate('radarState()'); L('  dézoom', s['region'], sorted({x[0] for x in s['steps']}), g.inner_text('#rkind'))
        except Exception as e: L('  ÉCHEC', str(e)[:250], g.inner_text('#rkind'), '|', g.inner_text('#kmsg')); g.screenshot(path=f'{O}{n}_echec.png')
        L('  requêtes MF', rq[0], f'{rq[1]/1e6:.1f} Mo', rq[2], 'erreurs', er[:3]); c.close()
