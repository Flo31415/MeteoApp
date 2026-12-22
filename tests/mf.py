import urllib.request, json, os, gzip, time
os.makedirs('probe', exist_ok=True); o=open('probe/report.txt','w')
def L(*a): print(*a,file=o)
B='https://ensemble-api.open-meteo.com/v1/ensemble?latitude=44.84&longitude=-0.58&timezone=auto&daily=precipitation_sum&forecast_days='
for m,n in [('ecmwf_ifs025',16),('ecmwf_ifs025',15),('icon_seamless',16),('gfs_seamless',16),('ecmwf_aifs025',16)]:
    try:
        t=time.time(); r=urllib.request.urlopen(urllib.request.Request(B+str(n)+'&models='+m,headers={'Accept-Encoding':'gzip'}),timeout=25); b=r.read(); k=len(b)
        j=json.loads(gzip.decompress(b) if r.headers.get('content-encoding')=='gzip' else b); D=j['daily']; ks=[x for x in D if x!='time']
        L(m,n,'octets',k,round(time.time()-t,1),'s membres',len(ks),ks[:3],D['time'][0],D['time'][-1]); 
        L('  nuls par jour',[sum(D[x][i] is None for x in ks) for i in range(len(D['time']))]); L('  moyenne',[round(sum((D[x][i] or 0) for x in ks)/len(ks),1) for i in range(len(D['time']))]); L('  p10-p90',[(lambda v:(v[len(v)//10],v[len(v)*9//10]))(sorted((D[x][i] or 0) for x in ks)) for i in range(len(D['time']))])
    except Exception as e: L(m,e, getattr(e,'read',lambda:b'')()[:200])
r=json.loads(urllib.request.urlopen('https://api.open-meteo.com/v1/forecast?latitude=44.84&longitude=-0.58&timezone=auto&daily=precipitation_sum&forecast_days=16&models=meteofrance_arome_france_hd,meteofrance_arpege_europe,ecmwf_ifs,best_match',timeout=25).read())
for k,v in r['daily'].items(): L(k,v)
