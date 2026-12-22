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
KEY=os.environ['KEY'].strip(); _L=L
def L(*a): _L(*[str(x).replace(KEY,'[clé]') for x in a])
KEY=os.environ['KEY'].strip()
ev("localStorage.mfkey="+json.dumps(KEY)+";setPlace({name:'Bordeaux',lat:44.84,lon:-.58,cc:'FR'});1"); t=time.time()
for _ in range(25):
    time.sleep(1); m=ev("data&&data.meas?JSON.stringify(data.meas):''")
    if m and not str(m).startswith('ERR'): break
L('mesures', round(time.time()-t,1), 's', m); ev("document.querySelector('#air').scrollIntoView();1"); time.sleep(1); shot('d_air')
ev("document.querySelector('[data-radar]').click()"); time.sleep(14); shot('e_radar'); L('radar', ev("$('rtime').textContent+' | '+$('rkind').textContent"))
ev("(async()=>{for(let i=0;i<4;i++){document.querySelector('.maplibregl-ctrl-zoom-in').click();await new Promise(r=>setTimeout(r,900))}})()"); time.sleep(5); shot('f_zoom'); L('zoom', ev("$('rkind').textContent"))
sh('adb shell input keyevent 4'); time.sleep(1); ev("openSearch();1"); time.sleep(1); shot('g_liste'); L('suppression', ev("document.querySelector('[data-del]').click();JSON.stringify([favs.length,undo.p.name])"))
sh('adb shell input keyevent 4'); time.sleep(1); L('retour', ev("$('search').hidden"))
L('mem', sh('adb shell cat /proc/meminfo | head -3')); L('position', ev("place=null;locate();1")); fix(14); time.sleep(5); L('  ->', ev("JSON.stringify(place)+' '+$('msg').textContent")); shot('c_position')
L(sh('adb shell dumpsys activity exit-info fr.flo.meteo | grep -E "reason|description" | head -4'))
