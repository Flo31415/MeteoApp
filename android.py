import subprocess, re, time, os
os.makedirs('probe', exist_ok=True); log = open('probe/report.txt', 'w')
def L(*a): print(*a, file=log, flush=True); print(*a, flush=True)
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True, errors='replace').stdout
def ui(): sh('adb shell uiautomator dump /sdcard/u.xml'); return sh('adb shell cat /sdcard/u.xml')
def find(t, wait=40):
    e = time.time() + wait
    while time.time() < e:
        x = ui(); m = re.search(r'(?:text|content-desc)="[^"]*' + t + r'[^"]*"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
        if m: a, b, c, d = map(int, m.groups()); return (a + c) // 2, (b + d) // 2
        time.sleep(1.5)
def tap(t, wait=40):
    p = find(t, wait); L('  toucher', t, p); 
    if p: sh(f'adb shell input tap {p[0]} {p[1]}')
    return p
def shot(n): sh(f'adb exec-out screencap -p > probe/{n}.png')
def start(): sh('adb shell am start -W -n fr.flo.meteo/.MainActivity')
sh('adb shell settings put secure location_mode 3'); sh('adb emu geo fix -1.55 43.48'); sh('adb logcat -c')
L(sh('adb shell dumpsys package com.google.android.webview | grep -m1 versionName'), sh('adb shell wm size'))
L(sh('adb install -r old.apk')); sh('adb shell pm grant fr.flo.meteo android.permission.ACCESS_COARSE_LOCATION'); start()
for _ in range(6): sh('adb emu geo fix -1.55 43.48'); time.sleep(1)
time.sleep(12); shot('a_v12')
if not find('Voir le radar', 10): # sans position : on passe par la recherche
    tap('Rechercher', 5) ; sh('adb shell input text Biarritz'); time.sleep(4); tap('Pyr', 10); time.sleep(6)
tap('Ajouter aux favoris'); time.sleep(1); shot('b_favori'); sh('adb shell am force-stop fr.flo.meteo')
L(sh('adb install -r new.apk')); start(); time.sleep(14); shot('c_v13'); L('favori conservé', bool(find('Retirer des favoris', 15)))
tap('Voir le radar'); time.sleep(20); shot('d_radar'); L('  libellé', re.findall(r'text="([^"]*(?:adar|évision|ndisponible|harge)[^"]*)"', ui()))
p = find('Lire', 5); L('lecture', p); tap('Lire', 5); time.sleep(22); shot('e_futur'); L('  libellé', re.findall(r'text="([^"]*(?:adar|évision|ndisponible|harge)[^"]*)"', ui()))
sh('adb shell input keyevent 4'); time.sleep(2); shot('f_retour'); L('retour accueil', bool(find('Voir le radar', 8)))
sh('adb shell am force-stop fr.flo.meteo'); start(); time.sleep(8); L('2e lancement', bool(find('Retirer des favoris', 15)))
L(sh("adb logcat -d | grep -E 'chromium|AndroidRuntime|FATAL' | grep -iE 'console|fatal|exception|error' | tail -25"))
