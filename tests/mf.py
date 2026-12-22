import subprocess, os
os.makedirs('probe', exist_ok=True)
subprocess.run('mkdir -p /tmp/a/lib && cd /tmp/a && npm init -y >/dev/null && npm i pngjs >/dev/null 2>&1', shell=True)
open('/tmp/a/pt.mjs', 'w').write(r'''
import fs from 'fs'; import {createRequire} from 'module'; const {PNG}=createRequire('/tmp/a/')('pngjs');
const KEY=process.env.KEY.trim(); globalThis.localStorage={getItem:()=>KEY,setItem(){},removeItem(){}}; const out=[],L=(...a)=>{out.push(a.map(String).join(' ').replaceAll(KEY,'[clé]'));fs.writeFileSync(process.env.OUT,out.join('\n'))};
const F=await import('./mf.mjs'),C=await import('./radar-core.mjs');
const buf=await (await fetch('https://public-api.meteofrance.fr/public/DPRadar/v1/mosaiques/METROPOLE/observations/LAME_D_EAU/produit?maille=500',{headers:{apikey:KEY}})).arrayBuffer(); const R=await F.readRadar(buf); L('taille radar Ko',buf.byteLength/1024|0,new Date(R.t).toISOString());
const j=await (await fetch('https://api.rainviewer.com/public/weather-maps.json')).json(),P=j.radar.past; const N=512,n=64;
let ti=P.length-1; while(ti&&P[ti].time*1000>R.t)ti--; const T=P[ti].time*1000; L('image RV la plus proche',new Date(T).toISOString());
const tile=async(f,x,y)=>PNG.sync.read(Buffer.from(await (await fetch(`${j.host}${f.path}/256/6/${x}/${y}/2/1_0.png`)).arrayBuffer()));
const mos=async(f,x0,y0)=>{const g=new Uint8Array(N*N);for(let i=0;i<4;i++){const p=await tile(f,x0+(i&1),y0+(i>>1)),d=C.decode(p.data);for(let y=0;y<256;y++)for(let x=0;x<256;x++)g[(y+(i>>1)*256)*N+x+(i&1)*256]=d[y*256+x]}return g};
const rate=(a,px,py)=>{let s=0;for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++){const v=a[(py+y)*N+px+x];if(v>=38)s+=10**((v-55)/16)}return s/9};
const x0=31,y0=21,res={},M={}; const all={};for(let i=0;i<P.length;i++)all[i]=await mos(P[i],x0,y0);
const score=(k,p,o)=>{const m=M[k]||=[0,0,0,0];m[(o?0:2)+(p?0:1)]++};
for(const lead of [1,2,3,4,6]){const b=ti-lead;if(b<4)continue;const fl=C.flowOf([4,3,2,1,0].map(d=>all[b-d]),N),adv=C.advect(all[b],N,fl.v,fl.C,lead);
 const run=P[b].time*1000; let g=null; try{g=await F.field(run,T+(R.t>T?300000:0),{s:42.5,n:50.5,w:-4,e:7.5})}catch(e){L('PIAF',lead,e.message)}
 for(let la=42.7;la<50.3;la+=.05)for(let lo=-3.8;lo<7.3;lo+=.05){const t=F.rain(R,la,lo);if(t===null)continue;const X=(lo+180)/360*n,r=la*Math.PI/180,Y=(1-Math.asinh(Math.tan(r))/Math.PI)/2*n,px=Math.floor((X-x0)*256),py=Math.floor((Y-y0)*256);if(px<1||py<1||px>N-2||py>N-2)continue;
  const e=rate(adv,px,py),p=g?F.at(g,la,lo)||0:0,o=t>=.2;
  for(const th of [.1,.2]){score(lead*10+' prol>='+th,e>=th,o);score(lead*10+' piaf>='+th,p>=th,o);score(lead*10+' max>='+th,Math.max(e,p)>=th,o);score(lead*10+' moy>='+th,(e+p)/2>=th,o)}}
}
for(const k in M){const [h,m,f]=M[k];L(k.padEnd(16),'vues',(h/(h+m)*100).toFixed(0)+'%','fausses',(f/(h+f)*100).toFixed(0)+'%','score',(h/(h+m+f)*100).toFixed(0),'n',h+m)}
''')
A = 'app/src/main/assets/'
s = open(A+'mf.js').read(); open('/tmp/a/mf.mjs','w').write(s)
open('/tmp/a/radar-core.mjs','w').write(open(A+'radar-core.js').read()); open('/tmp/a/lib/jsfive.mjs','w').write(open(A+'lib/jsfive.mjs').read())
r = subprocess.run(['node', '/tmp/a/pt.mjs'], capture_output=True, text=True, env={**os.environ, 'OUT': os.path.abspath('probe/report.txt')})
if r.returncode: open('probe/report.txt', 'a').write((r.stdout + r.stderr)[-1500:].replace(os.environ['KEY'].strip(), '[clé]'))
