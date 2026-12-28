import {plan,CHECKS} from './boot.mjs';
const $=x=>document.getElementById(x);const key='quenne-boot-beta6-checks';let checked=[];
try{const s=JSON.parse(localStorage.getItem(key)||'[]');if(Array.isArray(s)&&s.every(x=>Number.isInteger(x)&&x>=0&&x<CHECKS.length))checked=[...new Set(s)]}catch{}
const list=$('boot-checks');
for(const [i,label] of CHECKS.entries()){
 const l=document.createElement('label'),c=document.createElement('input');c.type='checkbox';c.checked=checked.includes(i);c.addEventListener('change',()=>{checked=c.checked?[...new Set([...checked,i])]:checked.filter(x=>x!==i);try{localStorage.setItem(key,JSON.stringify(checked))}catch{};render()});l.append(c,document.createTextNode(label));list.append(l)
}
function read(){return plan($('boot-target').value,Number($('boot-ram').value),$('boot-firmware').value,checked)}
function render(){try{const p=read();$('boot-result').textContent=p.mode+' · '+p.guest_ram_gib+' GiB RAM · '+p.firmware.toUpperCase()+' firmware · diskless optical boot.';$('boot-advice').textContent=p.recommended_ram_met?'RAM meets the proposed 4 GiB live-test allocation.':'Below the proposed 4 GiB live-test allocation; desktop startup may fail.';$('boot-progress').textContent=p.manual_evidence.length+' / '+CHECKS.length+' self-reported checks';$('boot-export').disabled=false}catch(e){$('boot-result').textContent=e.message;$('boot-export').disabled=true}}
for(const id of ['boot-target','boot-ram','boot-firmware'])$(id).addEventListener('input',render);
$('boot-export').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(read(),null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='quenne-beta6-boot-test-plan.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
render();
