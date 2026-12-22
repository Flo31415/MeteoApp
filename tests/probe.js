const fs=require('fs');fs.mkdirSync('probe',{recursive:true});(async()=>{let o='';
const X=(la,lo,z)=>{const n=2**z,r=la*Math.PI/180;return[Math.floor((lo+180)/360*n),Math.floor((1-Math.asinh(Math.tan(r))/Math.PI)/2*n)]};
for(const [n,a,b] of [['NY',40.71,-74],['Berlin',52.52,13.4],['Bdx',44.84,-.58]])for(const z of [6,8,10]){const[x,y]=X(a,b,z);const r=await fetch(`https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2&STYLE=normal&TILEMATRIXSET=PM&FORMAT=image/png&TILEMATRIX=${z}&TILEROW=${y}&TILECOL=${x}`);const d=Buffer.from(await r.arrayBuffer());o+=`${n} ${z} ${r.status} ${d.length}\n`;fs.writeFileSync(`probe/i_${n}_${z}.png`,d)}
fs.writeFileSync('probe/report.txt',o)})()
