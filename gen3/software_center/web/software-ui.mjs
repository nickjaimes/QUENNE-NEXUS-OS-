import {findApps,buildPlan,commandFor} from './software.mjs';
const $=id=>document.getElementById(id), grid=$('software-grid'), status=$('software-status');
const key='quenne-beta4-plan-v1';
const catalog=[
 {"id":"libreoffice","name":"LibreOffice","category":"Office","description":"Documents, spreadsheets and presentations.","apt":"libreoffice","flatpak":"org.libreoffice.LibreOffice","command":"libreoffice","profile":"Balanced"},
 {"id":"gimp","name":"GIMP","category":"Creative","description":"Photo retouching and image editing.","apt":"gimp","flatpak":"org.gimp.GIMP","command":"gimp","profile":"Balanced"},
 {"id":"darktable","name":"Darktable","category":"Creative","description":"RAW photography workflow.","apt":"darktable","flatpak":"org.darktable.Darktable","command":"darktable","profile":"Performance"},
 {"id":"kdenlive","name":"Kdenlive","category":"Creative","description":"Multitrack video editing.","apt":"kdenlive","flatpak":"org.kde.kdenlive","command":"kdenlive","profile":"Performance"},
 {"id":"blender","name":"Blender","category":"Creative","description":"3D modeling, animation and rendering.","apt":"blender","flatpak":"org.blender.Blender","command":"blender","profile":"Performance"},
 {"id":"obs","name":"OBS Studio","category":"Media","description":"Recording and live streaming.","apt":"obs-studio","flatpak":"com.obsproject.Studio","command":"obs","profile":"Performance"},
 {"id":"audacity","name":"Audacity","category":"Media","description":"Audio recording and editing.","apt":"audacity","flatpak":"org.audacityteam.Audacity","command":"audacity","profile":"Balanced"},
 {"id":"vlc","name":"VLC","category":"Media","description":"Video and audio playback.","apt":"vlc","flatpak":"org.videolan.VLC","command":"vlc","profile":"Balanced"},
 {"id":"firefox","name":"Firefox ESR","category":"Internet","description":"Extended-support browser (APT); standard Firefox via Flatpak.","apt":"firefox-esr","flatpak":"org.mozilla.firefox","command":"firefox-esr","profile":"Balanced"},
 {"id":"inkscape","name":"Inkscape","category":"Creative","description":"Vector design and illustration.","apt":"inkscape","flatpak":"org.inkscape.Inkscape","command":"inkscape","profile":"Balanced"},
 {"id":"git","name":"Git","category":"Development","description":"Distributed source version control.","apt":"git","flatpak":null,"command":"git","profile":"Economy"},
 {"id":"python","name":"Python 3","category":"Development","description":"Programming and automation runtime.","apt":"python3","flatpak":null,"command":"python3","profile":"Economy"}
];
let selected=[];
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
 try{const saved=JSON.parse(localStorage.getItem(key)||'[]');buildPlan(catalog,saved);selected=saved;}catch{selected=[]}
 for(const cat of [...new Set(catalog.map(a=>a.category))]){const option=el('option','',cat);option.value=cat;$('software-category').append(option)}
 for(const id of ['software-search','software-category','software-manager'])$(id).addEventListener('input',render);
 $('software-clear').onclick=()=>{selected=[];persist();render()};
 $('software-export').onclick=()=>{const plan=buildPlan(catalog,selected);const data={version:'0.3.0-beta.4',mode:'installation-plan-only',applications:plan};const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download='quenne-linux-install-plan.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
 status.textContent='Browser planning mode';render();
}catch(e){status.textContent='Catalog unavailable';grid.textContent=e.message;}
