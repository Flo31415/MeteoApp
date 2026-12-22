const fs=require('fs');fs.mkdirSync('probe',{recursive:true});let o='';const L=s=>{o+=s+'\n'};
(async()=>{
 const S='https://openmeteo.s3.amazonaws.com/';
 let t=await(await fetch(S+'?list-type=2&prefix=data_spatial/&delimiter=/')).text();const P=[...t.matchAll(/<Prefix>data_spatial\/([^<]+)\/<\/Prefix>/g)].map(x=>x[1]);L('MODELS '+P.join(' '));
 for(const m of P.filter(m=>/arome|arpege_europe|ecmwf_ifs$|icon|hrrr|hrdps|rdps|msm|ukmo|nordic|knmi|dmi|aladin|claef|gfs013/.test(m)&&!/upper|eps|ens|model_level/.test(m))){const r=await fetch(`${S}data_spatial/${m}/latest.json`);if(!r.ok){L(m+' '+r.status);continue}const j=await r.json();const v=j.valid_times||[];L(`${m} ref=${j.reference_time} mod=${j.last_modified_time} n=${v.length} ${v[0]}..${v.at(-1)} step2=${v[1]} P=${j.variables.includes('precipitation')} keys=${Object.keys(j)}`)}
 t=await(await fetch(S+'?list-type=2&max-keys=6&prefix=data_spatial/ecmwf_ifs/2026/12/22/')).text();L([...t.matchAll(/<Key>([^<]+)<\/Key>.*?<Size>(\d+)/g)].map(x=>x[1]+' '+x[2]).join('\n'));
 for(const [n,z,x,y] of [['z2',2,2,1],['z6fr',6,31,22]])for(const h of ['https://tilecache.rainviewer.com']){const r=await fetch(`${h}/v2/coverage/0/256/${z}/${x}/${y}/0/0_0.png`);L(`cov ${n} ${r.status} ${r.headers.get('access-control-allow-origin')}`);fs.writeFileSync(`probe/cov_${n}.png`,Buffer.from(await r.arrayBuffer()))}
 const r=await fetch(S+'data_spatial/ecmwf_ifs/latest.json',{method:'HEAD',headers:{Origin:'https://x.y'}});L('expose '+r.headers.get('access-control-expose-headers')+' '+r.headers.get('access-control-allow-origin'));
})().catch(e=>L(e.stack)).finally(()=>fs.writeFileSync('probe/report.txt',o));
