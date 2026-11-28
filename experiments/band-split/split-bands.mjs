function lowpass(cutoff,rate,taps){
 if(!Number.isFinite(rate)||rate<=0||!Number.isFinite(cutoff)||cutoff<=0||cutoff>=rate/2||!Number.isInteger(taps)||taps<3||taps%2!==1)throw Error("invalid FIR specification");
 const d=(taps-1)/2,f=cutoff/rate;
 const h=Array.from({length:taps},(_,i)=>{const m=i-d;const sinc=m===0?2*f:Math.sin(2*Math.PI*f*m)/(Math.PI*m);return sinc*(.54-.46*Math.cos(2*Math.PI*i/(taps-1)))});
 const sum=h.reduce((a,b)=>a+b,0);return h.map(v=>v/sum);
}

function convolve(x,h){
 const y=new Float64Array(x.length+h.length-1);
 for(let n=0;n<x.length;n++)for(let k=0;k<h.length;k++)y[n+k]+=x[n]*h[k];
 return y;
}

export function splitBands(input,rate,crossovers,taps=257){
 if(!input.length||!Array.from(input).every(Number.isFinite))throw Error("invalid audio");
 if(!Number.isFinite(rate)||rate<=0||!Number.isInteger(taps)||taps<3||taps%2!==1||!Array.isArray(crossovers)||crossovers.length===0||crossovers.some((f,i)=>!Number.isFinite(f)||f<=0||f>=rate/2||(i>0&&f<=crossovers[i-1])))throw Error("invalid crossovers");
 const delay=(taps-1)/2,filtered=crossovers.map(f=>convolve(input,lowpass(f,rate,taps)));
 const length=input.length+taps-1;
 const delayed=Float64Array.from({length},(_,i)=>i>=delay&&i<delay+input.length?input[i-delay]:0);
 const bands=[filtered[0]];
 for(let i=1;i<filtered.length;i++)bands.push(Float64Array.from(filtered[i],(v,j)=>v-filtered[i-1][j]));
 bands.push(Float64Array.from(delayed,(v,j)=>v-filtered[filtered.length-1][j]));
 return {bands,delay,delayed};
}
