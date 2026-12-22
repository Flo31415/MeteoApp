import subprocess, re, time, os
os.makedirs('probe', exist_ok=True); log = open('probe/report.txt', 'w')
def L(*a): print(*a, file=log, flush=True); print(*a, flush=True)
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True, errors='replace').stdout
import json, itertools, urllib.request, websocket
ids = itertools.count(1)
def ev(js, wait=False):
    try:
        pid = sh('adb shell pidof fr.flo.meteo').strip(); sh(f'adb forward tcp:9222 localabstract:webview_devtools_remote_{pid}')
        t = [x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json', timeout=10)) if x['type'] == 'page'][0]
        w = websocket.create_connection(t['webSocketDebuggerUrl'], timeout=30, suppress_origin=True); w.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': js, 'returnByValue': True, 'awaitPromise': True}}))
        while True:
            m = json.loads(w.recv())
            if m.get('id') == 1: w.close(); return m['result'].get('exceptionDetails', {}).get('exception', {}).get('description') or m['result']['result'].get('value')
    except Exception as e: return 'ERR ' + repr(e)[:150]
def fix(n):
    for _ in range(n): sh('adb emu geo fix -1.55 43.48'); time.sleep(1)
def shot(n): sh(f'adb exec-out screencap -p > probe/{n}.png')
def start(): sh('adb shell am start -W -n fr.flo.meteo/.MainActivity')
sh('adb shell settings put secure location_mode 3'); sh('adb emu geo fix -1.55 43.48'); sh('adb logcat -c')
L(sh('adb shell dumpsys package com.google.android.webview | grep -m1 versionName'), sh('adb shell wm size'))
L(sh('adb install -r old.apk')); sh('adb shell pm grant fr.flo.meteo android.permission.ACCESS_COARSE_LOCATION'); start(); time.sleep(6)
L('v1.2', ev("setPlace({name:'Biarritz',sub:'France',lat:43.48,lon:-1.55,cc:'FR'});toggleFav(place);location.origin+' '+JSON.stringify(favs)")); time.sleep(8); shot('a_v12'); sh('adb shell am force-stop fr.flo.meteo')
L(sh('adb install -r new.apk')); start(); time.sleep(16); shot('b_v13'); L('v1.3', ev("location.origin+' '+JSON.stringify(favs)+' | '+$('temp').textContent+' '+$('model').textContent+' | '+$('rain').innerText"))
L('mem', sh('adb shell cat /proc/meminfo | head -3')); L('position', ev("place=null;locate();1")); fix(14); time.sleep(5); L('  ->', ev("JSON.stringify(place)+' '+$('msg').textContent")); shot('c_position')
KEY=os.environ['KEY'].strip(); _L=L
def L(*a): _L(*[str(x).replace(KEY,'[clé]') for x in a])
ev("openKey();1"); time.sleep(2); ev("$('kval').value="+json.dumps(KEY)+";$('ksave').click();1"); time.sleep(14); L('clé', ev("$('key').hidden+' '+$('kmsg').textContent")); shot('d_radar')
st="$('rtime').textContent+' | '+$('rkind').textContent+' | '+$('rnote').textContent+' | '+radarState().steps.map(s=>s[0]).join()"
L('radar', ev(st))
for n, k, q in (('e_piaf1','piaf',5),('f_piaf3','piaf',14),('g_modele','model',0)): ev(f"(()=>{{const i=radarState().steps.findIndex(s=>s[0]==='{k}')+{q};$('rpos').value=i;$('rpos').dispatchEvent(new Event('input'))}})()"); time.sleep(7); shot(n); L(n, ev("$('rtime').textContent+' | '+$('rkind').textContent"))
L('lecture 500 m (ms)', ev("(async()=>{const F=await import('./mf.js');const r=await fetch('https://public-api.meteofrance.fr/public/DPRadar/v1/mosaiques/METROPOLE/observations/LAME_D_EAU/produit?maille=500',{headers:{apikey:F.getKey()}});const b=await r.arrayBuffer();const t=performance.now();await F.readRadar(b);return performance.now()-t|0})()"))
sh('adb shell input keyevent 4'); time.sleep(2); L('retour', ev("$('radar').hidden")); shot('h_retour')
sh('adb shell am force-stop fr.flo.meteo'); start(); time.sleep(9); L('2e lancement', ev("JSON.stringify(favs)+' '+$('temp').textContent+' clé gardée '+(localStorage.mfkey||'').length+' | '+$('rain').querySelector('b').textContent+' '+[...new Set(data.rain.map(s=>s.m))]")); shot('i_accueil')
L(sh("adb logcat -d | grep -iE 'fr.flo.meteo|crash|DEBUG   |AndroidRuntime|lowmemory|lmkd|Killing|RenderProcess|OutOfMemory' | grep -v 'cr_\\|simple_\\|nativeloader' | tail -60"))
