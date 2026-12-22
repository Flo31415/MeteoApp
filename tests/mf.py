import subprocess, os
os.makedirs('probe', exist_ok=True)
open('/tmp/pt.mjs', 'w').write(r'''
import fs from 'fs'; const KEY=process.env.KEY.trim(); globalThis.localStorage={getItem:()=>KEY,setItem(){},removeItem(){}};
const A=process.cwd()+'/app/src/main/assets/'; fs.mkdirSync('/tmp/a/lib',{recursive:true}); fs.writeFileSync('/tmp/a/package.json','{"type":"module"}'); for(const f of ['mf.js','radar-core.js','lib/jsfive.mjs'])fs.copyFileSync(A+f,'/tmp/a/'+f); fs.copyFileSync(A+'models.js','/tmp/m.cjs');
const F=await import('/tmp/a/mf.js'),{createRequire}=await import('module'),M=createRequire('/tmp/')('/tmp/m.cjs'); const out=[],L=(...a)=>out.push(a.map(String).join(' ').replaceAll(KEY,'[clé]'));
const buf=await (await fetch('https://public-api.meteofrance.fr/public/DPRadar/v1/mosaiques/METROPOLE/observations/LAME_D_EAU/produit?maille=500',{headers:{apikey:KEY}})).arrayBuffer(); const R=await F.readRadar(buf); const run=await F.latestRun();
L('maintenant',new Date().toISOString().slice(11,16),'radar',new Date(R.t).toISOString().slice(11,16),'calcul PIAF',new Date(run).toISOString().slice(11,16));
const near=(la,lo,k)=>{let m=0;for(let y=-k;y<=k;y+=.5)for(let x=-k;x<=k;x+=.5)if(x*x+y*y<=k*k)m=Math.max(m,F.rain(R,la+y/111.2,lo+x/111.2/Math.cos(la*Math.PI/180))||0);return m};
for(const [n,la,lo] of [['Bordeaux',44.84,-.58],['Bordeaux Victoire',44.83,-.573],['Mérignac',44.83,-.65],['Pessac',44.80,-.63],['Arcachon',44.66,-1.17],['Mont-de-Marsan',43.89,-.5],['Biarritz',43.48,-1.55]]){
 const p=await F.point(la,lo).catch(e=>e.message); const a=await (await fetch(M.rainUrl(la,lo,'FR').url,{signal:AbortSignal.timeout(12000)}).catch(()=>({json:()=>null}))).json();
 L(n,'| radar ici',(F.rain(R,la,lo)||0).toFixed(2),'1km',near(la,lo,1).toFixed(2),'3km',near(la,lo,3).toFixed(2),'mm/h | PIAF 15min',Array.isArray(p)?p.slice(0,8).map(x=>new Date(x.end).toISOString().slice(11,16)+'='+x.mm.toFixed(2)).join(' '):p,'| AROME',a?M.mergeRain(a,M.rainUrl(la,lo,'FR').chain).slice(0,6).map(s=>s.mm).join(' '):'-')}
// Désaccord sur toute la France : radar maintenant / PIAF pour les minutes qui suivent
const box={s:42.5,n:50.5,w:-4,e:7.5},t=Math.floor(Date.now()/300000)*300000+300000,g=await F.field(run,t,box),g0=await F.field(run,run+300000,box); let c={};const add=k=>c[k]=(c[k]||0)+1;
for(let la=42.7;la<50.3;la+=.05)for(let lo=-3.8;lo<7.3;lo+=.05){const r=F.rain(R,la,lo);if(r===null)continue;const p=F.at(g,la,lo)||0,q=F.at(g0,la,lo)||0,cl=r>=2.5?'forte':r>=.5?'nette':r>=.2?'faible':r>=.1?'trace':'sec';add('total '+cl);if(p>=.2)add('PIAF mouillé '+cl);if(q>=.2)add('PIAF+5 mouillé '+cl)}
L(JSON.stringify(c)); fs.writeFileSync('probe/report.txt',out.join('\n'));
''')
r = subprocess.run(['node', '/tmp/pt.mjs'], capture_output=True, text=True)
if r.returncode: open('probe/report.txt', 'w').write((r.stdout + r.stderr)[-1500:].replace(os.environ['KEY'].strip(), '[clé]'))
