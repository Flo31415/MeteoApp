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
L('position', ev("place=null;locate();1")); fix(14); time.sleep(5); L('  ->', ev("JSON.stringify(place)+' '+$('msg').textContent")); shot('c_position')
ev("document.querySelector('[data-radar]').click()"); time.sleep(18); shot('d_radar'); L('radar', ev("$('rtime').textContent+' | '+$('rkind').textContent+' | '+JSON.stringify(window.radarState&&{r:radarState().region,n:radarState().steps.length})"))
for n, i in (('e_futur', 12), ('f_modele', 14), ('g_loin', 24)): ev(f"$('rpos').value={i};$('rpos').dispatchEvent(new Event('input'))"); time.sleep(7); shot(n); L(n, ev("$('rtime').textContent+' | '+$('rkind').textContent"))
L('calcul', ev("import('./radar-core.js').then(C=>{const g=[0,1,2,3,4].map(k=>{const a=new Uint8Array(1048576);for(let i=0;i<a.length;i++)a[i]=(i>>7)%9<3?70:0;return a});const t=performance.now();const f=C.flowOf(g,1024);const u=performance.now();C.advect(g[4],1024,f.v,f.C,6);return [u-t|0,performance.now()-u|0]+' ms'})"))
sh('adb shell input keyevent 4'); time.sleep(2); L('retour', ev("$('radar').hidden")); shot('h_retour')
sh('adb shell am force-stop fr.flo.meteo'); start(); time.sleep(9); L('2e lancement', ev("JSON.stringify(favs)+' '+$('temp').textContent"))
L(sh("adb logcat -d | grep -E 'chromium|AndroidRuntime|FATAL' | grep -iE 'console|fatal|exception|error' | tail -25"))
