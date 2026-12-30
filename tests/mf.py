import subprocess, os
os.makedirs('probe', exist_ok=True)
open('/tmp/q.cjs','w').write(r'''
const M=require(process.cwd()+'/app/src/main/assets/models.js'),out=[],L=(...a)=>out.push(a.join(' '));
const J=async u=>{for(let i=0;i<4;i++)try{return await (await fetch(u,{signal:AbortSignal.timeout(12000)})).json()}catch(e){L('réessai',e.message)}};
(async()=>{L(new Date().toISOString());
for(const [n,la,lo] of [['Bordeaux',44.84,-.58],['Mont-de-Marsan',43.89,-.5],['Arcachon',44.66,-1.17]]){
 L('##',n); const src=['meteofrance_arome_france_hd','meteofrance_arome_france','meteofrance_arpege_europe','icon_d2','icon_eu','ecmwf_ifs','ecmwf_ifs025','gfs_seamless','best_match','ecmwf_aifs025_single','ukmo_seamless'];
 const j=await J(`https://api.open-meteo.com/v1/forecast?latitude=${la}&longitude=${lo}&timezone=auto&forecast_days=7&hourly=precipitation&daily=precipitation_sum&models=${src}`);
 if(!j?.daily){L(JSON.stringify(j));continue} L('jours',j.daily.time.join(' ')); for(const k in j.daily)if(k!=='time')L(k.replace('precipitation_sum_',''),j.daily[k].join(' '));
 const i0=j.hourly.time.indexOf('2027-01-02T00:00'); for(const k of ['meteofrance_arpege_europe','ecmwf_ifs'])L('horaire',k,(j.hourly['precipitation_'+k]||[]).slice(i0,i0+25).join(' '));
 const e=M.digest(await J(M.longUrl(la,lo))); L('ensemble',Object.entries(e).map(([k,v])=>k.slice(5)+'='+v.toFixed(1)).join(' '));
 const c=M.chainFor(la,lo,'FR'); const u=M.forecastUrl?M.forecastUrl(la,lo,c):null; L('chaine',JSON.stringify(c).slice(0,400),'url',u&&(u.url||u)); if(u){const f=M.mergeForecast(await J(u.url||u),u.chain||c); L('APPLI',f.days.map(d=>d.date.slice(5)+'='+(d.mm??'?')).join(' ')); L('APPLI horaire samedi',f.hours.filter(h=>h.time.startsWith('2027-01-02')).map(h=>h.time.slice(11,13)+'h '+h.mm+' '+(h.mw||h.m||'')).join(' | '))}
}
})().catch(e=>L(e.stack)).finally(()=>require('fs').writeFileSync('probe/report.txt',out.join('\n')));
''')
subprocess.run(['node','/tmp/q.cjs'])
