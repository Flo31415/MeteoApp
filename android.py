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
ev("setPlace({name:'Lille',sub:'France',lat:50.63,lon:3.06,cc:'FR'});toggleFav(place);1"); time.sleep(12); sh('adb shell am force-stop fr.flo.meteo')
L(sh('adb install -r new.apk')); start(); t0=time.time(); seen=[]
while time.time()-t0<20:
    x=ev("$('view').hidden?'':$('rain').innerText.replace(/\\n+/g,' | ')")
    if not seen or seen[-1]!=x: seen.append(x); L(round(time.time()-t0,1),'s',x)
    time.sleep(.2)
L('favoris gardés', ev("JSON.stringify(favs)")); shot('a')
S=lambda x0,y0,x1,y1,ms: sh(f'adb shell input swipe {x0} {y0} {x1} {y1} {ms}')
a=ev('data.at'); S(540,900,540,1050,300); time.sleep(3); L('petit geste sans effet', ev('data.at')==a)
S(900,1500,200,1520,400); time.sleep(1); L('horizontal', ev('data.at')==a, 'défilé', ev("$('hours').scrollLeft"))
S(540,1800,540,700,400); time.sleep(1.5); y=ev('scrollY'); S(540,900,540,1100,300); time.sleep(1.5); L('depuis le milieu', y, ev('scrollY'), ev('data.at')==a); ev('scrollTo(0,0)'); time.sleep(.5)
p=subprocess.Popen('adb shell input swipe 540 800 540 1600 1500',shell=True); time.sleep(1.2); shot('tire'); p.wait(); time.sleep(.3); shot('tourne'); L('en cours', ev("$('pull').className"))
time.sleep(10); L('tiré', ev('data.at')!=a, ev("$('pull').className"), ev("$('upd').textContent")); shot('apres')
L('jours', ev("$('days').innerText.replace(/\\n+/g,' ')"), ev("!$('long')")); ev("$('days').scrollIntoView();1"); time.sleep(1); shot('jours')
L('plantages', len(re.findall('FATAL EXCEPTION', sh('adb logcat -d'))))
