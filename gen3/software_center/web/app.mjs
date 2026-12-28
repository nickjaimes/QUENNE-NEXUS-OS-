import {binary,quantum,photonic,neuro} from './engines.mjs';
const $=id=>document.getElementById(id), fmt=x=>Number(x.toFixed(6)).toString(), percent=x=>(x*100).toFixed(1)+'%';
const engines=[
 {id:'binary',title:'Binary Edge',symbol:'▦',color:'#79dfba',mode:'Native computation',operation:'Matrix multiplication',desc:'Multiply two 2 × 2 integer matrices. Each output cell is a dot product of a row and column.',defaults:{a0:1,a1:2,a2:3,a3:4,b0:5,b1:6,b2:7,b3:8},compute:p=>binary([[p.a0,p.a1],[p.a2,p.a3]],[[p.b0,p.b1],[p.b2,p.b3]])},
 {id:'quantum',title:'Quantum Edge',symbol:'◉',color:'#9ebaff',mode:'Statevector simulation',operation:'Entanglement circuit',desc:'Rotate the first qubit, then apply controlled-X gates to the remaining qubits. Compare theoretical probabilities with simulated samples.',defaults:{qubits:3,angle:90,shots:1024,seed:42},fields:[['qubits','Qubits',2,5,1],['angle','Rotation angle (°)',0,180,1],['shots','Samples',1,4096,1],['seed','Seed',0,2147483647,1,'number']],compute:p=>quantum(p.qubits,p.angle,p.shots,p.seed)},
 {id:'photonic',title:'Photonic Edge',symbol:'✦',color:'#f1c97d',mode:'Optical simulation',operation:'Coherent interferometer',desc:'Mix two ideal optical fields through repeated lossless two-port stages. Change the relative phase to explore interference.',defaults:{a:1000,b:0,mix:45,phase:0,stages:1},fields:[['a','Input A (milli-amplitude)',0,1000,1],['b','Input B (milli-amplitude)',0,1000,1],['mix','Mixing angle (°)',0,90,1],['phase','Relative phase (°)',-180,180,1],['stages','Optical stages',1,32,1]],compute:p=>photonic(p.a,p.b,p.mix,p.phase,p.stages)},
 {id:'neuro',title:'Neuromorphic Edge',symbol:'⌘',color:'#d5a8ff',mode:'Spiking simulation',operation:'Two-neuron network',desc:'Two leaky integrate-and-fire neurons with a one-step delayed synapse from A to B. Positive weights excite; negative weights inhibit.',defaults:{a:100,b:0,w:100,steps:20},fields:[['a','Neuron A drive',0,100,1],['b','Neuron B drive',0,100,1],['w','Synaptic weight',-100,100,1],['steps','Simulation steps',10,500,1]],compute:p=>neuro(p.a,p.b,p.w,p.steps)}
];
let active=0,params=engines.map(e=>({...e.defaults})),runs=engines.map(()=>null),errors=engines.map(()=>null);
const metric=(label,value)=>'<div class="metric"><small>'+label+'</small><strong>'+value+'</strong></div>';
const row=(label,value,max,display)=>'<div class="barrow"><span>'+label+'</span><div class="bartrack"><div class="bar" style="width:'+Math.max(0,Math.min(100,(max?value/max:0)*100))+'%"></div></div><span>'+display+'</span></div>';
function drawTabs(){
 $('tabs').innerHTML=engines.map((e,i)=>'<button type="button" class="tab '+(active===i?'active':'')+'" style="--col:'+e.color+'" data-tab="'+i+'" aria-pressed="'+(active===i)+'"><span class="symbol" aria-hidden="true">'+e.symbol+'</span><span><strong>'+e.title+'</strong><small>'+e.mode+'</small></span></button>').join('');
 $('tabs').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>choose(Number(b.dataset.tab))));
}
function choose(i){active=i;render()}
function clear(i){params[i]={...engines[i].defaults};runs[i]=null;errors[i]=null}
function renderControls(){
 const e=engines[active],p=params[active];let fields='';
 if(e.id==='binary'){
   fields='<div class="matrices">'+['a','b'].map((m,k)=>'<div><div class="fieldlegend">Matrix '+m.toUpperCase()+'</div><div class="matrix">'+Array.from({length:4},(_,i)=>'<input aria-label="Matrix '+m.toUpperCase()+' row '+(Math.floor(i/2)+1)+' column '+(i%2+1)+'" data-key="'+m+i+'" type="number" min="-10000" max="10000" step="1" value="'+(p[m+i]??'')+'" required>').join('')+'</div></div>').join('<strong>×</strong>')+'</div>';
 }else fields=e.fields.map(([key,label,min,max,step,type])=>'<div class="field"><label for="f-'+key+'">'+label+'</label>'+(type==='number'?'<input id="f-'+key+'" type="number" data-key="'+key+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+(p[key]??'')+'" required>':'<div class="sliderline"><input id="f-'+key+'" type="range" data-key="'+key+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+p[key]+'"><output for="f-'+key+'" id="o-'+key+'">'+p[key]+'</output></div>')+'</div>').join('');
 $('controls').innerHTML='<p class="eyebrow" style="color:'+e.color+'">'+e.title+'</p><h2>'+e.operation+'</h2><p class="description">'+e.desc+'</p><form class="controlform"><div class="fields">'+fields+'</div><div class="controlsfooter"><button class="primary" type="submit">Run '+e.title+'</button><button class="secondary" type="button" id="reset">Reset</button></div></form>';
 $('controls').querySelectorAll('input').forEach(input=>input.addEventListener('input',()=>{const k=input.dataset.key;params[active][k]=input.value===''?null:Number(input.value);if($('o-'+k))$('o-'+k).textContent=input.value;runs[active]=null;errors[active]=null;drawResult();drawOverview()}));
 $('controls').querySelector('form').addEventListener('submit',ev=>{ev.preventDefault();run(active);drawResult();drawOverview()});
 $('reset').addEventListener('click',()=>{clear(active);render()});
}
function run(i){
 const start=performance.now();try{const p={...params[i]};const result=engines[i].compute(p);runs[i]={engine:engines[i].id,parameters:p,result,elapsed_ms:performance.now()-start,execution:'browser_cpu',physical_acceleration_verified:false};errors[i]=null}
 catch(err){errors[i]=err.message;runs[i]=null}
}
function drawResult(){
 const e=engines[active],r=runs[active];$('result-title').textContent=e.title+' results';$('results').style.setProperty('--engine',e.color);$('export').disabled=!r;$('elapsed').textContent=r?r.elapsed_ms.toFixed(3)+' ms · browser wall time':'';
 $('status').textContent=errors[active]?'Check input':r?'Completed':'Ready';$('status').classList.toggle('error',!!errors[active]);
 if(errors[active]){$('results').innerHTML='';const d=document.createElement('div');d.className='error-text';d.textContent=errors[active];$('results').append(d);return}
 if(!r){$('results').innerHTML='<div class="placeholder">Adjust the parameters and run the engine to see your results here.</div>';return}
 const x=r.result;
 if(e.id==='binary')$('results').innerHTML='<p class="hint">Exact matrix product</p><div class="resultmatrix">'+x.matrix.flat().map(v=>'<div>'+v+'</div>').join('')+'</div><div class="metrics">'+metric('Scalar products',x.scalar_products)+metric('Output dimensions','2 × 2')+'</div>';
 if(e.id==='quantum')$('results').innerHTML='<div class="metrics">'+metric('Samples',x.shots)+metric('Probability sum',fmt(x.probability_sum))+'</div><p class="hint">Theoretical probability · state</p>'+x.states.filter(s=>s.probability>1e-12||s.count).map(s=>row('|'+s.state+'⟩',s.probability,1,percent(s.probability))).join('')+'<p class="hint">Observed simulated samples</p>'+x.states.filter(s=>s.probability>1e-12||s.count).map(s=>row('|'+s.state+'⟩',s.count,x.shots,s.count.toString())).join('')+'<p class="hint">Seeded browser sampler; individual counts may differ from the Python edition.</p>';
 if(e.id==='photonic')$('results').innerHTML='<div class="metrics">'+metric('Input power',fmt(x.input_power))+metric('Output power',fmt(x.output_power))+metric('Power residual',fmt(x.residual))+metric('Stages',x.stages)+'</div><p class="hint">Normalized output intensities (ideal model)</p>'+x.intensities.map((v,i)=>row('Port '+(i+1),v,x.input_power,fmt(v))).join('')+'<p class="hint">Complex output fields: '+x.fields.map((a,i)=>'Port '+(i+1)+': '+fmt(a[0])+(a[1]>=0?' + ':' − ')+fmt(Math.abs(a[1]))+'i').join(' · ')+'</p>';
 if(e.id==='neuro'){
 $('results').innerHTML='<div class="metrics">'+metric('Neuron A spikes',x.spike_counts[0])+metric('Neuron B spikes',x.spike_counts[1])+'</div><p class="hint">Spike raster · simulation steps 0–'+(x.steps-1)+'</p><canvas class="spikes" id="raster" role="img" aria-label="Spike raster for neurons A and B"></canvas><p class="hint">Leak 0.85 · threshold 1 · one-step synaptic delay</p>';
 const canvas=$('raster'),dpr=Math.min(devicePixelRatio||1,2);canvas.width=canvas.clientWidth*dpr;canvas.height=canvas.clientHeight*dpr;const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);let W=canvas.clientWidth,H=canvas.clientHeight;ctx.font='12px system-ui';ctx.fillStyle='#b8c8d8';ctx.fillText('A',8,31);ctx.fillText('B',8,77);[0,1].forEach(i=>{const y=28+i*46;ctx.strokeStyle='#3b4d61';ctx.beginPath();ctx.moveTo(28,y);ctx.lineTo(W-9,y);ctx.stroke();ctx.strokeStyle=i?'#c2a1f7':'#76dcc3';x.spike_steps[i].forEach(t=>{const z=28+t/Math.max(1,x.steps-1)*(W-38);ctx.beginPath();ctx.moveTo(z,y-13);ctx.lineTo(z,y+13);ctx.stroke()})});
 }
}
function drawOverview(){$('overview').innerHTML=engines.map((e,i)=>'<button data-engine="'+i+'"><strong style="color:'+e.color+'">'+e.title+'</strong><small class="'+(runs[i]?'done':'')+'">'+(errors[i]?'Input error':runs[i]?'Completed · '+runs[i].elapsed_ms.toFixed(3)+' ms':'Not run')+'</small></button>').join('');$('overview').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{choose(Number(b.dataset.engine));$('controls').scrollIntoView({block:'start',behavior:'smooth'})}))}
function render(){drawTabs();renderControls();drawResult();drawOverview()}
$('run-all').addEventListener('click',()=>{engines.forEach((_,i)=>run(i));drawResult();drawOverview()});
$('reset-all').addEventListener('click',()=>{engines.forEach((_,i)=>clear(i));render()});
$('export').addEventListener('click',()=>{const r=runs[active];if(!r)return;const url=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='quenne-'+r.engine+'-result.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
window.addEventListener('resize',()=>{if(active===3&&runs[3])drawResult()});render();
