const fs=require('fs');fs.mkdirSync('probe',{recursive:true});let o='';const L=s=>{o+=s+'\n'};
const P=[['Bordeaux',44.84,-.58],['Brest',48.39,-4.49],['Berlin',52.52,13.4],['Zurich',47.37,8.54],['Londres',51.5,-.12],['Varsovie',52.23,21],['New_York',40.71,-74],['Sydney',-33.87,151.2]];
(async()=>{
 const g=u=>fetch(u,{headers:{Origin:'null'}});
 for(const [n,a,b] of P){
  const m='meteofrance_arome_france_hd_15min,meteofrance_arome_france_15min,dwd_icon_d2_15min,ncep_hrrr_conus_15min,best_match';
  let r=await g(`https://api.open-meteo.com/v1/forecast?latitude=${a}&longitude=${b}&minutely_15=precipitation,snowfall,weather_code&forecast_minutely_15=24&timezone=auto&models=${m}`),j=await r.json();
  L(`## ${n} ${r.status} ${j.reason||''} ${j.minutely_15?j.minutely_15.time[0]:''}`);if(j.minutely_15)for(const k in j.minutely_15)if(/^precip/.test(k))L(`  ${k} ${j.minutely_15[k].map(x=>x===null?'.':x).join(' ')}`);
  fs.writeFileSync(`probe/m_${n}.json`,JSON.stringify(j));
  r=await g(`https://air-quality-api.open-meteo.com/v1/air-quality?latitude=${a}&longitude=${b}&hourly=european_aqi,pm2_5,pm10,nitrogen_dioxide,ozone,sulphur_dioxide,alder_pollen,birch_pollen,grass_pollen,mugwort_pollen,olive_pollen,ragweed_pollen&timezone=auto&forecast_days=4`);j=await r.json();
  L(`  AIR ${r.status} cors=${r.headers.get('access-control-allow-origin')} ${j.reason||''}`);if(j.hourly)L('    '+Object.keys(j.hourly).filter(k=>k!='time').map(k=>`${k}:${j.hourly[k].filter(x=>x!==null).length}/${j.hourly[k][13]}`).join(' '));
  fs.writeFileSync(`probe/air_${n}.json`,JSON.stringify(j));
 }
 let r=await g('https://api.rainviewer.com/public/weather-maps.json'),j=await r.json();L('RV '+r.status+' '+r.headers.get('access-control-allow-origin')+' '+JSON.stringify(j).slice(0,900));fs.writeFileSync('probe/rv.json',JSON.stringify(j));
 const f=j.radar.past.at(-1).path;
 for(const [z,x,y] of [[5,15,11],[6,31,23],[7,63,46],[8,127,92]])for(const c of [2,4]){r=await g(`${j.host}${f}/512/${z}/${x}/${y}/${c}/1_1.png`);const b=Buffer.from(await r.arrayBuffer());L(`tile z${z} c${c} ${r.status} ${r.headers.get('content-type')} ${b.length}`);fs.writeFileSync(`probe/r_${z}_${c}.png`,b)}
 for(const [n,u] of [['geopf','https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2&STYLE=normal&TILEMATRIXSET=PM&FORMAT=image/png&TILEMATRIX=7&TILEROW=46&TILECOL=63'],['osm','https://tile.openstreetmap.org/7/63/46.png'],['carto','https://a.basemaps.cartocdn.com/light_all/7/63/46@2x.png']]){r=await fetch(u,{headers:{'User-Agent':'fr.flo.meteo/1.2'}});const b=Buffer.from(await r.arrayBuffer());L(`BASE ${n} ${r.status} ${b.length}`);fs.writeFileSync(`probe/b_${n}.png`,b)}
})().catch(e=>L(e.stack)).finally(()=>fs.writeFileSync('probe/report.txt',o));
