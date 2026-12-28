import {findApps,buildPlan,commandFor} from './software.mjs';
const $=id=>document.getElementById(id), grid=$('software-grid'), status=$('software-status');
const key='quenne-beta4-plan-v1';
let catalog=[], selected=[];
function el(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;}
function persist(){try{localStorage.setItem(key,JSON.stringify(selected));}catch{status.textContent='Storage unavailable — plan stays in this session';}}
function render(){
 const manager=$('software-manager').value, apps=findApps(catalog,$('software-search').value,$('software-category').value,manager);
 grid.replaceChildren();$('software-count').textContent=apps.length+' available';
 for(const a of apps){
  const card=el('article','software-card');const icon=el('span','software-icon',a.name.slice(0,2).toUpperCase());
  const head=el('div','software-card-head');head.append(icon,el('h3','',a.name));card.append(head,el('p','',a.description),el('small','',a.category+' · '+a.profile+' profile (advisory)'),el('code','',a[manager]));
  const existing=selected.find(x=>x.id===a.id);const button=el('button',existing?'secondary':'primary',existing?'Remove from plan':'Add to plan');
  button.type='button';button.onclick=()=>{selected=existing?selected.filter(x=>x.id!==a.id):[...selected,{id:a.id,manager}];persist();render()};card.append(button);grid.append(card);
 }
 if(!apps.length)grid.append(el('p','','No matching applications.'));
 const plan=buildPlan(catalog,selected);
 $('software-plan').textContent=plan.length?plan.map(a=>a.command).join('\n'):'Add applications to prepare a local Linux installation plan.';
 $('software-selected').textContent=plan.length+' selected';
 $('software-export').disabled=!plan.length;$('software-clear').disabled=!plan.length;
}
try{
 const response=await fetch('./software-catalog.json');if(!response.ok)throw Error('Catalog unavailable');catalog=await response.json();
 try{const saved=JSON.parse(localStorage.getItem(key)||'[]');buildPlan(catalog,saved);selected=saved;}catch{selected=[]}
 for(const cat of [...new Set(catalog.map(a=>a.category))]){const option=el('option','',cat);option.value=cat;$('software-category').append(option)}
 for(const id of ['software-search','software-category','software-manager'])$(id).addEventListener('input',render);
 $('software-clear').onclick=()=>{selected=[];persist();render()};
 $('software-export').onclick=()=>{const plan=buildPlan(catalog,selected);const data={version:'0.3.0-beta.4',mode:'installation-plan-only',applications:plan};const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download='quenne-linux-install-plan.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
 status.textContent='Browser planning mode';render();
}catch(e){status.textContent='Catalog unavailable';grid.textContent=e.message;}
