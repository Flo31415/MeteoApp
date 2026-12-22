const fs=require('fs');fs.mkdirSync('probe',{recursive:true});let o='';const L=s=>{o+=s+'\n'};
const g=(u,h={})=>fetch(u,{headers:{Origin:'null',...h}});
const X=(la,lo,z)=>{const n=2**z,r=la*Math.PI/180;return[Math.floor((lo+180)/360*n),Math.floor((1-Math.asinh(Math.tan(r))/Math.PI)/2*n)]};
(async()=>{
 for(const h of ['https://map-tiles.open-meteo.com/data_spatial','https://openmeteo.s3.amazonaws.com/data_spatial'])for(const m of ['ecmwf_ifs','ecmwf_ifs025','meteofrance_arome_france_hd','meteofrance_arome_france_hd_15min','meteofrance_arome_france0025','dwd_icon_eu','dwd_icon_d2','dwd_icon_d2_15min','ncep_hrrr_conus','ncep_gfs013','dwd_icon']){
  try{const r=await g(`${h}/${m}/latest.json`);const t=await r.text();L(`${h.slice(8,20)} ${m} ${r.status} acao=${r.headers.get('access-control-allow-origin')} ${t.replace(/"variables":\[[^\]]*\]/,'').slice(0,330)} PRECIP=${(t.match(/"[a-z_]*(precip|rain|shower)[a-z_]*"/g)||[]).join()}`)}catch(e){L(m+' '+e.message)}}
 for(const u of ['https://tiles.openfreemap.org/styles/positron','https://tiles.openfreemap.org/styles/dark','https://tiles.openfreemap.org/planet']){const r=await g(u);const t=await r.text();L(`${u} ${r.status} ${r.headers.get('access-control-allow-origin')} ${t.length}`);fs.writeFileSync('probe/'+u.split('/').pop()+'.json',t)}
 const j=await(await g('https://api.rainviewer.com/public/weather-maps.json')).json();
 // Images complètes sur 2 h pour évaluer l'extrapolation : 3x3 tuiles z6 autour de plusieurs lieux
 const R={fr:[45.5,1],uk:[53,-3],de:[51,10],us:[40,-85],br:[-23,-47],jp:[36,138],au:[-28,152],it:[42,13]};
 for(const [n,[a,b]] of Object.entries(R)){const[x,y]=X(a,b,6);let s=0;for(let i=0;i<j.radar.past.length;i++){const f=j.radar.past[i];for(let dx=0;dx<2;dx++)for(let dy=0;dy<2;dy++){const r=await g(`${j.host}${f.path}/256/6/${x+dx}/${y+dy}/2/1_1.png`);const d=Buffer.from(await r.arrayBuffer());s+=d.length;if(i==0&&!dx&&!dy)L(`rv ${n} ${r.status} acao=${r.headers.get('access-control-allow-origin')}`);fs.writeFileSync(`probe/rv_${n}_${i}_${dx}_${dy}.png`,d);await new Promise(r=>setTimeout(r,620))}}L(`  octets ${s}`)}
 const c=await g(`${j.host}/v2/coverage/0/512/0/0/0/0/0_0.png`);fs.writeFileSync('probe/cov.png',Buffer.from(await c.arrayBuffer()));
 const t=await g('https://www.rainviewer.com/files/rainviewer_api_colors_table.csv');L('csv '+t.status);fs.writeFileSync('probe/colors.csv',await t.text());
})().catch(e=>L(e.stack)).finally(()=>fs.writeFileSync('probe/report.txt',o));
