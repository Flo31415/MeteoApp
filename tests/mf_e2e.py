# Essai réel : carte, zoom, mesures de l'air, suppression d'une ville. La clé vient de l'environnement et n'est jamais écrite.
import mimetypes, os, re, urllib.request
from playwright.sync_api import sync_playwright
A = os.path.join(os.path.dirname(__file__), '../app/src/main/assets/'); O = 'probe/'; os.makedirs(O, exist_ok=True); log = open(O + 'report.txt', 'w'); K = os.environ.get('KEY', '').strip()
def L(*a):
    s = ' '.join(map(str, a)); s = s.replace(K, '[clé]') if K else s; print(s, file=log, flush=True)
P = [('Bordeaux', 44.84, -.58, 'FR', 1), ('Bordeaux', 44.84, -.58, 'FR', 1), ('Lyon', 45.76, 4.84, 'FR', 1), ('Tokyo', 35.68, 139.69, 'JP', 0), ('Londres', 51.5, -.12, 'GB', 0)]
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    for n, (name, la, lo, cc, k) in enumerate(P):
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
            g.goto('https://appassets.androidplatform.net/index.html'); g.wait_for_selector('#view:not([hidden])', timeout=45000); g.wait_for_timeout(13000)
            L(f'## {name}', g.inner_text('#air').replace('\n', ' ')[:420]); g.locator('#air').screenshot(path=f'{O}{n}_air.png')
            g.click('[data-radar]'); g.wait_for_function("window.radarState&&radarState().steps[radarState().cur]?.[2]", timeout=60000); g.wait_for_timeout(3500); L('  ', g.inner_text('#rkind'), g.inner_text('#rnote')); g.screenshot(path=f'{O}{n}_z0.png')
            for i in range(3): g.click('.maplibregl-ctrl-zoom-in'); g.wait_for_timeout(700)
            g.wait_for_timeout(4000); L('   zoom +3', g.evaluate('radarState().region'), g.inner_text('#rkind')); g.screenshot(path=f'{O}{n}_z3.png'); q = mf[0]
            for i in range(3): g.click('.maplibregl-ctrl-zoom-in'); g.wait_for_timeout(700)
            g.mouse.move(200, 400); g.mouse.down(); g.mouse.move(80, 300, steps=5); g.mouse.up(); g.wait_for_timeout(4500); L('   zoom +6 et déplacé', g.evaluate('radarState().region'), g.inner_text('#rkind'), 'requêtes MF en plus', mf[0] - q); g.screenshot(path=f'{O}{n}_z6.png')
            for i in range(5): g.click('.maplibregl-ctrl-zoom-in', timeout=3000) if g.is_enabled('.maplibregl-ctrl-zoom-in') else None; g.wait_for_timeout(500)
            if n == 0:
                g.evaluate('goBack()'); g.click('#fav'); g.evaluate("setPlace({name:'Biarritz',sub:'France',lat:43.48,lon:-1.55,cc:'FR'})"); g.wait_for_timeout(2500); g.click('#fav'); g.click('#place'); g.wait_for_timeout(400); g.screenshot(path=O + 'liste.png')
                g.click('[aria-label="Supprimer Biarritz"]'); L('   supprimé', g.inner_text('#list').replace('\n', ' / '), g.evaluate('[favs.length,saved.length]')); g.screenshot(path=O + 'liste2.png'); g.click('[data-undo]'); L('   annulé', g.inner_text('#list').replace('\n', ' / ')); g.click('[aria-label="Supprimer Bordeaux"]'); L('   reste', g.evaluate('favs.map(x=>x.name).join()'))
        except Exception as e: L('  ÉCHEC', str(e)[:300], g.inner_text('#rkind')); g.screenshot(path=f'{O}{n}_echec.png')
        L('  erreurs', er[:3]); c.close()
