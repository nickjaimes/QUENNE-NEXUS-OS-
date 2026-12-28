import {binary,photonic,quantum,neuro} from './engines.mjs';
export const CAPS={economy:[256,40,2],balanced:[1024,100,3],detail:[4096,250,5]};
const round=x=>Math.round(x*1e12)/1e12||0;
export function fusion(p){
 if(!p||Object.keys(p).sort().join(',')!=='profile,seed,signal_a,signal_b'||!Object.hasOwn(CAPS,p.profile)||
 !Number.isInteger(p.signal_a)||p.signal_a<0||p.signal_a>100||!Number.isInteger(p.signal_b)||p.signal_b<0||p.signal_b>100||
 !Number.isInteger(p.seed)||p.seed<0||p.seed>2147483647)throw Error('Invalid fusion input.');
 const start=performance.now(),stages=[];
 function call(engine,fn){const t=performance.now(),r=fn();stages.push({engine,elapsed_ms:performance.now()-t,result:r});return r}
 const b=call('binary',()=>binary([[3,1],[1,3]],[[p.signal_a,0],[p.signal_b,0]]));
 const [a,c]=b.matrix.map(v=>Math.round(v[0]/4)),contrast=Math.abs(a-c),high=contrast>=25;
 const [sc,tc,qc]=CAPS[p.profile],shots=high?sc:sc/2,steps=high?tc:tc/2,qubits=high?qc:2,mix=high?30:45;
 const route={branch:high?'high_contrast':'low_contrast',contrast,threshold:25,profile:p.profile,shots,steps,qubits,mix_deg:mix,shots_cap:sc,steps_cap:tc,qubits_cap:qc};
 const o=call('photonic',()=>photonic(a*10,c*10,mix,0,1));
 const [pa,pb]=o.intensities.map(round),power=pa+pb,ratio=power?Math.min(1,Math.max(0,pb/power)):0;
 const angle=Math.round(2*Math.asin(Math.sqrt(ratio))*180/Math.PI);
 const q=call('quantum',()=>quantum(qubits,angle,shots,p.seed)),prob=round(q.states.at(-1).probability);
 const strength=Math.max(a,c),drives=[Math.round(strength*(1-prob)),Math.round(strength*prob)];
 const n=call('neuromorphic',()=>neuro(drives[0],drives[1],80,steps));
 return {version:'0.3.0-beta.3',inputs:{...p},route,transfers:{binary_to_photonic:[a,c],photonic_to_quantum:{port_b_power_fraction:ratio,angle_deg:angle},quantum_to_neuromorphic:{all_ones_probability:prob,drives}},stages,summary:{spike_counts:n.spike_counts,optical_power_residual:round(o.residual),quantum_probability_sum:round(q.probability_sum)},wall_ms:performance.now()-start,backend:'browser_cpu',physical_acceleration_verified:false,distributed_execution:false,speedup_verified:false};
}
