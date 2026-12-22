import os, json
from playwright.sync_api import sync_playwright
A = 'app/src/main/assets/'; os.makedirs('probe', exist_ok=True); L = []
H = '<!DOCTYPE html><link rel=stylesheet href=lib/maplibre-gl.css><style>body{margin:0}#m{width:390px;height:560px}</style><div id=m></div><script type=module>import * as G from "./lib/maplibre-gl.mjs";const q=new URLSearchParams(location.search);const m=window.m=new G.Map({container:"m",style:"https://tiles.openfreemap.org/styles/"+q.get("s"),center:[-0.58,44.84],zoom:+q.get("z")});m.once("idle",()=>window.ok=1)</script>'
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); c = b.new_context(viewport={'width': 390, 'height': 560}); g = c.new_page()
    def srv(r):
        f = r.request.url.split('.net/')[1].split('?')[0]
        if f == 's.html': return r.fulfill(body=H, content_type='text/html')
        r.fulfill(path=A + f, content_type='text/javascript' if f.endswith('js') else 'text/css')
    c.route('https://appassets.androidplatform.net/**', srv)
    for s in ('liberty', 'bright', 'positron', 'fiord', 'dark'):
        for z in (7.5, 13):
            try: g.goto(f'https://appassets.androidplatform.net/s.html?s={s}&z={z}'); g.wait_for_function('window.ok', timeout=40000); g.screenshot(path=f'probe/{s}_{z}.png'); L.append(f'{s} {z} ok')
            except Exception as e: L.append(f'{s} {z} {str(e)[:100]}')
        try: json.dump(g.evaluate('m.getStyle()'), open(f'probe/{s}.json', 'w'))
        except Exception as e: L.append(str(e)[:80])
open('probe/report.txt', 'w').write('\n'.join(L))
