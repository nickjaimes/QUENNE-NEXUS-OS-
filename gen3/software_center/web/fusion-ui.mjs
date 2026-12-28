import {fusion} from './fusion.mjs';
const $=x=>document.getElementById(x);
const form=$('fusion-form'),out=$('fusion-output'),exportBtn=$('fusion-export'),status=$('fusion-status');
let result=null;
const fmt=x=>Number(x.toFixed(6)).toString();
function read(){return {signal_a:Number($('signal-a').value),signal_b:Number($('signal-b').value),profile:$('profile').value,seed:42}}
function clear(){result=null;exportBtn.disabled=true;status.textContent='Ready';status.classList.remove('error');out.innerHTML='<div class="placeholder">Run the fusion pipeline to see how data is passed through all four engines.</div>'}
for(const el of [$('signal-a'),$('signal-b'),$('profile')])el.addEventListener('input',()=>{$('signal-a-value').textContent=$('signal-a').value;$('signal-b-value').textContent=$('signal-b').value;clear()});
const metric=(l,v)=>'<div class="metric"><small>'+l+'</small><strong>'+v+'</strong></div>';
function draw(){
 const r=result,t=r.transfers,route=r.route,n=r.summary;const items=[
 ['Binary','#79dfba','Weighted signal',t.binary_to_photonic.join(' / '),'to optical fields'],
 ['Photonic','#f1c97d','Port B share',(t.photonic_to_quantum.port_b_power_fraction*100).toFixed(2)+'%','to rotation '+t.photonic_to_quantum.angle_deg+'°'],
 ['Quantum','#9ebaff','All-ones probability',(t.quantum_to_neuromorphic.all_ones_probability*100).toFixed(2)+'%','to neuron drives '+t.quantum_to_neuromorphic.drives.join(' / ')],
 ['Neuromorphic','#d5a8ff','Spike counts',n.spike_counts.join(' / '),'A / B neurons']
 ];
 out.innerHTML='<div class="route-result"><strong>'+ (route.branch==='high_contrast'?'High contrast route':'Low contrast route')+'</strong><span>Contrast '+route.contrast+' · threshold 25</span></div><div class="fusion-stages">'+items.map((v,i)=>'<article class="fusion-stage" style="--stage:'+v[1]+'"><h3>'+v[0]+'</h3><small>'+v[2]+'</small><strong>'+v[3]+'</strong><span>'+v[4]+'</span><small>'+r.stages[i].elapsed_ms.toFixed(3)+' ms</small></article>').join('')+'</div><div class="metrics fusion-metrics">'+metric('Quantum samples',route.shots+' / '+route.shots_cap)+metric('Neuron steps',route.steps+' / '+route.steps_cap)+metric('Simulated qubits',route.qubits)+metric('Optical power residual',fmt(n.optical_power_residual))+'</div><p class="hint">Local wall time: '+r.wall_ms.toFixed(3)+' ms. The selected work units are capped by the profile, not measurements of energy or speedup.</p>';
 status.textContent='Completed';exportBtn.disabled=false;
}
form.addEventListener('submit',e=>{e.preventDefault();try{result=fusion(read());draw()}catch(err){clear();status.textContent='Check input';status.classList.add('error');out.textContent=err.message}});
$('fusion-reset').addEventListener('click',()=>{form.reset();$('signal-a-value').textContent='80';$('signal-b-value').textContent='40';clear()});
exportBtn.addEventListener('click',()=>{if(!result)return;const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='quenne-adaptive-fusion-result.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
clear();
