const D=Math.PI/180;
const integer=(v,min,max)=>{if(!Number.isInteger(v)||v<min||v>max)throw Error('Enter an integer from '+min+' to '+max+'.');return v};
export function binary(a,b){
 if(!Array.isArray(a)||!Array.isArray(b)||a.length!==2||b.length!==2||[...a,...b].some(r=>!Array.isArray(r)||r.length!==2))throw Error('Enter two 2 × 2 matrices.');
 [...a,...b].flat().forEach(v=>integer(v,-10000,10000));
 return {matrix:a.map(r=>b[0].map((_,j)=>r.reduce((s,x,k)=>s+x*b[k][j],0))),scalar_products:8};
}
export function quantum(n,angle,shots,seed){
 integer(n,2,5);integer(angle,0,180);integer(shots,1,4096);integer(seed,0,2147483647);
 const size=2**n,state=Array(size).fill(0);state[0]=Math.cos(angle*D/2);state[1]=Math.sin(angle*D/2);
 for(let t=1;t<n;t++)for(let i=0;i<size;i++)if((i&1)&&!(i&(1<<t))){const j=i|(1<<t);[state[i],state[j]]=[state[j],state[i]]}
 const probabilities=state.map(v=>v*v),counts=Array(size).fill(0);let x=seed>>>0;
 for(let s=0;s<shots;s++){x=(Math.imul(1664525,x)+1013904223)>>>0;let r=x/4294967296,i=0;while(i<size-1&&r>=probabilities[i]){r-=probabilities[i];i++}counts[i]++}
 return {states:probabilities.map((p,i)=>({state:i.toString(2).padStart(n,'0'),probability:p,count:counts[i]})),probability_sum:probabilities.reduce((a,b)=>a+b,0),shots,seed,sampler:'browser seeded LCG'};
}
export function photonic(a,b,mix,phase,stages=1){
 integer(a,0,1000);integer(b,0,1000);integer(mix,0,90);integer(phase,-180,180);integer(stages,1,32);
 let u=[a/1000,0],v=[b/1000,0],c=Math.cos(mix*D),s=Math.sin(mix*D),cp=Math.cos(phase*D),sp=Math.sin(phase*D);
 const power=w=>w[0]**2+w[1]**2,initial=power(u)+power(v);
 for(let i=0;i<stages;i++){const w=[v[0]*cp-v[1]*sp,v[0]*sp+v[1]*cp];[u,v]=[[c*u[0]+s*w[0],c*u[1]+s*w[1]],[-s*u[0]+c*w[0],-s*u[1]+c*w[1]]]}
 const intensities=[power(u),power(v)],total=intensities[0]+intensities[1];return {fields:[u,v],intensities,input_power:initial,output_power:total,residual:total-initial,stages};
}
export function neuro(a,b,w,steps){
 integer(a,0,100);integer(b,0,100);integer(w,-100,100);integer(steps,10,500);
 const voltage=[0,0],spikes=[[],[]];let prev=0;
 for(let t=0;t<steps;t++){voltage[0]=Math.max(0,.85*voltage[0]+a/100);voltage[1]=Math.max(0,.85*voltage[1]+b/100+w*prev/100);let next=0;
 for(let i=0;i<2;i++)if(voltage[i]>=1){spikes[i].push(t);voltage[i]=0;if(i===0)next=1}prev=next}
 return {spike_steps:spikes,spike_counts:spikes.map(x=>x.length),steps,decay:.85,threshold:1};
}
