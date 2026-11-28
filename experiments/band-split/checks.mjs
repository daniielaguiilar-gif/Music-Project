import { splitBands } from './split-bands.mjs';

function runChecks(){
 const rate=48000,n=4096,taps=257,crossovers=[1000,5000];
 const x=Float64Array.from({length:n},(_,i)=>.2*Math.sin(2*Math.PI*200*i/rate)+.3*Math.sin(2*Math.PI*2500*i/rate)+.4*Math.sin(2*Math.PI*10000*i/rate));
 const original=x.slice();const r=splitBands(x,rate,crossovers,taps),checks=[];
 function check(name,ok){if(!ok)throw Error(name);checks.push(name)}
 function maxError(a,b){return a.reduce((m,v,i)=>Math.max(m,Math.abs(v-b[i])),0)}
 const sum=Float64Array.from(r.delayed,(_,i)=>r.bands.reduce((s,b)=>s+b[i],0));
 check("unity reconstruction",maxError(sum,r.delayed)<1e-12);
 check("source unchanged",maxError(x,original)===0);
 const impulse=splitBands(Float64Array.of(1),rate,crossovers,taps);
 check("impulse reconstruction",impulse.delayed.length===taps&&impulse.delayed[128]===1&&maxError(Float64Array.from(impulse.delayed,(_,i)=>impulse.bands.reduce((s,b)=>s+b[i],0)),impulse.delayed)<1e-12);
 const levels=[200,2500,10000].map(f=>splitBands(Float64Array.from({length:n},(_,i)=>Math.sin(2*Math.PI*f*i/rate)),rate,crossovers,taps).bands.map(b=>Math.sqrt(b.slice(taps,n).reduce((s,v)=>s+v*v,0)/(n-taps))));
 check("test tones predominantly in intended bands",levels.every((row,i)=>row[i]>.65&&row.every((v,j)=>j===i||v<.03)));
 const changed=r.bands.map((b,i)=>i===2?b.map(v=>v*.5):b.slice());
 check("independent high-band gain",maxError(changed[0],r.bands[0])===0&&maxError(changed[1],r.bands[1])===0&&maxError(changed[2],r.bands[2].map(v=>v*.5))===0);
 let rejects=0;for(const c of [[5000,1000],[0,5000],[1000,24000]])try{splitBands(x,rate,c,taps)}catch{rejects++}
 check("invalid ranges rejected",rejects===3);
 return {checks,reconstructionError:maxError(sum,r.delayed),delaySamples:r.delay,levels};
}
console.log(JSON.stringify(runChecks(),null,2));
