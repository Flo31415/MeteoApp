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
time.sleep(4); sh('adb shell am force-stop fr.flo.meteo')
L(sh('adb install -r new.apk').strip()); start(); time.sleep(9); ev("setPlace({name:'Lille',sub:'France',lat:50.63,lon:3.06,cc:'FR'});1"); time.sleep(12)
order=lambda: ev("[...document.querySelectorAll('#view>section')].map(t=>t.id).join(' ')")
R=lambda i: json.loads(ev("(()=>{const r=$('%s').getBoundingClientRect(),k=devicePixelRatio;return JSON.stringify([r.left*k+r.width*k/2,r.top*k,r.bottom*k,scrollY])})()"%i))
top=int(ev("Math.round((screen.height-innerHeight)*devicePixelRatio)")); L('ordre de départ', order(), 'barres px', top)
OFF=int((re.search(r'statusBars.*?frame=\[0,0\]\[1080,(\d+)\]', sh('adb shell dumpsys window'),re.S) or [0,0])[1]); L('décalage haut', OFF)
m=lambda a,x,y: sh(f'adb shell input motionevent {a} {int(x)} {int(y)}')
def drag(i,dy,hold=.8,name=None,steps=8,stay=0):
    x,a,b,_=R(i); y=max(a,120)+45+OFF; m('DOWN',x,y); time.sleep(hold); L('  tenue', i, ev('dragging'), ev("$('%s').className"%i))
    for k in range(1,steps+1): m('MOVE',x,y+dy*k/steps)
    time.sleep(stay)
    if name: shot(name)
    m('UP',x,y+dy); time.sleep(.6)
Z=lambda i,b='center': (ev("$('%s').scrollIntoView({block:'%s'});1"%(i,b)), time.sleep(.6))
shot('depart'); L('lignes', ev("document.querySelectorAll('.day').length+' '+$('more').innerText"))
L('repères', ev("[...document.querySelectorAll('#hours .dates div')].map(d=>d.offsetWidth/56+' h '+d.innerText).join(' / ')")); ev("$('hours').scrollLeft=[...document.querySelectorAll('#hours .dates div')][0].offsetWidth-150;1"); time.sleep(.6); shot('heures')
Z('days'); q=json.loads(ev("(()=>{const r=$('more').getBoundingClientRect(),k=devicePixelRatio;return JSON.stringify([(r.left+r.width/2)*k,(r.top+r.height/2)*k])})()")); sh(f'adb shell input tap {int(q[0])} {int(q[1]+OFF)}'); time.sleep(1); L('déroulé', ev("document.querySelectorAll('.day').length+' '+$('more').innerText")); shot('dix'); ev("$('more').click();1"); L('réduit', ev("document.querySelectorAll('.day').length"))
Z('rain'); r=R('rain'); a=R('air'); drag('rain', (a[2]-a[1])/2+80, name='tenue'); L('pluie sous air', order())
Z('rain'); ev("(async()=>{for(let i=0;i<60;i++){render();await new Promise(r=>setTimeout(r,50))}})();1"); drag('rain', -(a[2]-a[1])/2-160); L('retour, avec mises à jour pendant le geste', order())
Z('rain'); r=R('rain'); drag('rain', 230-(r[1]+45+OFF), stay=5, name='monte'); L('monté par défilement', order(), 'scroll', ev('scrollY'))
ev('scrollTo(0,0)'); time.sleep(.6); at=ev('data.at'); drag('rain', 700); time.sleep(1); L('descendu depuis le haut, sans actualiser', order(), ev('data.at')==at)
o=order(); Z('hourly'); ev("$('hours').scrollLeft=0;1"); r=R('hourly'); sh(f'adb shell input swipe 900 {int(r[1]+OFF+300)} 200 {int(r[1]+OFF+310)} 300'); time.sleep(1); L('défilement des heures', ev("$('hours').scrollLeft"), order()==o)
Z('rain'); q=json.loads(ev("(()=>{const r=document.querySelector('[data-radar]').getBoundingClientRect(),k=devicePixelRatio;return JSON.stringify([(r.left+r.width/2)*k,(r.top+r.height/2)*k])})()")); sh(f'adb shell input tap {int(q[0])} {int(q[1]+OFF)}'); time.sleep(2); L('radar ouvert par appui court', ev("!$('radar').hidden")); ev('goBack()')
sh('adb shell am force-stop fr.flo.meteo'); start(); time.sleep(8); L('après redémarrage', order()==o, order())
L('plantages', len(re.findall('FATAL EXCEPTION', sh('adb logcat -d'))))
