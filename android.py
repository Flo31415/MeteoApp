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

S=lambda: ev("[place&&place.name, !!(place&&place.here), !!data, locating, $('msg').hidden?'':$('msg').textContent, favs.length].join(' | ')")
stop=lambda: (time.sleep(1), sh('adb shell am force-stop fr.flo.meteo'))
LILLE="setPlace({name:'Lille',sub:'France',lat:50.63,lon:3.06,cc:'FR'});1"
def geo(lo,la,n=1):
    for _ in range(n): sh(f'adb emu geo fix {lo} {la}'); time.sleep(.7)
def watch(name, secs=14, g=None):
    t0=time.time(); last=None
    while time.time()-t0<secs:
        if g: geo(*g)
        x=S()
        if x!=last: L(f'  {name} {time.time()-t0:.1f}s', x); last=x
        time.sleep(.3)
ev(LILLE); time.sleep(6); L('ancienne version, ville choisie', S()); stop()
L(sh('adb install -r new.apk').strip()); start(); watch('1re ouverture, après mise à jour',18,(-1.55,43.48)); shot('a')
ev(LILLE); time.sleep(6); L('ville choisie', S()); stop(); start(); watch('réouverture',14,(-1.552,43.481)); L('coordonnées gardées', ev('place.lat+" "+place.lon')); shot('b')
ev(LILLE); time.sleep(5); sh('adb shell input keyevent HOME'); time.sleep(2); start(); time.sleep(4); L('retour rapide : garde la ville', S())
sh('adb shell input keyevent HOME'); time.sleep(2); ev('left-=600000;1'); start(); watch('retour après 10 min',10,(-1.55,43.48))
stop(); start(); time.sleep(.8); L('pendant la recherche', S(), ev("openSearch();locating=true;auto=true;1")); geo(-1.55,43.48,8); L('recherche ouverte pas fermée', ev("!$('search').hidden"), S()); ev(LILLE); geo(-1.55,43.48,5); L('ville choisie prioritaire', S())
stop(); sh('adb shell settings put secure location_mode 0'); start(); watch('localisation coupée',10); sh('adb shell settings put secure location_mode 3')
L('plantages', len(re.findall('FATAL EXCEPTION.*\n.*fr.flo', sh('adb logcat -d'))))
ev(LILLE); stop(); sh('adb shell pm revoke fr.flo.meteo android.permission.ACCESS_COARSE_LOCATION'); sh('adb shell pm set-permission-flags fr.flo.meteo android.permission.ACCESS_COARSE_LOCATION user-fixed'); start(); watch('position refusée',8); shot('c')
L('== fermetures'); L(sh("adb logcat -d -b all | grep -iE 'DEPENDENCY DIED|Process (fr.flo.meteo|com.google.android.gms[a-z.]*) .*died|Killing [0-9]+:(fr.flo|com.google.android.gms)|am_kill.*(fr.flo|gms)|am_crash|FATAL EXCEPTION|Force stopping|am_proc_died.*(flo|gms)' | cut -c1-230 | head -40"))
L(sh("adb shell dumpsys activity exit-info fr.flo.meteo | grep -E 'timestamp|reason=' | cut -c1-260 | head -24"))
