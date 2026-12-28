import {initial,restore,openApp,closeApp,settings,saveNote} from './desktop.mjs';
const $=id=>document.getElementById(id), root=$('desktop-workspace'), win=$('desktop-window'), task=$('desktop-taskbar'), key='quenne-desktop-beta5-v1';
let state=initial(), editing=null, draft=null;
try{state=restore(localStorage.getItem(key))}catch{}
const labels={files:'File workspace',notes:'Notes',settings:'System settings',monitor:'Engine monitor'};
const icons={files:'▱',notes:'▤',settings:'⚙',monitor:'◉'};
function node(tag,cls,text){const x=document.createElement(tag);if(cls)x.className=cls;if(text!==undefined)x.textContent=text;return x}
function button(label,action,cls='secondary'){const b=node('button',cls,label);b.type='button';b.onclick=action;return b}
function persist(){try{localStorage.setItem(key,JSON.stringify(state));$('desktop-feedback').textContent='Saved on this browser'}catch{$('desktop-feedback').textContent='Browser storage unavailable; changes are session only'}}
function switchApp(id){state=openApp(state,id);render()}
function noteEditor(id){editing=id;const n=state.notes.find(n=>n.id===id);draft={name:n?.name||'Untitled.txt',text:n?.text||''};switchApp('notes')}
function render(){
 root.dataset.theme=state.theme;task.replaceChildren();for(const id of state.open){const b=button(labels[id],()=>switchApp(id),state.active===id?'desktop-task active':'desktop-task');b.setAttribute('aria-pressed',String(state.active===id));task.append(b)}
 win.replaceChildren();if(!state.active){win.append(node('p','desktop-empty','Choose an application from the desktop launcher.'));return}
 const header=node('div','desktop-window-header');header.append(node('h3','',labels[state.active]),button('Close window',()=>{state=closeApp(state,state.active);render()}));win.append(header);
 const body=node('div','desktop-window-body');win.append(body);
 if(state.active==='files'){
  body.append(node('p','hint','Browser-local workspace · '+state.notes.length+' text files'),button('New text file',()=>noteEditor(null),'primary'));
  for(const n of state.notes){const r=node('div','desktop-file');r.append(node('span','',n.name),node('small','',n.text.length+' characters'),button('Open',()=>noteEditor(n.id)));body.append(r)}
 }else if(state.active==='notes'){
  if(!draft){editing=null;draft={name:'Untitled.txt',text:''}}
  const name=node('input','desktop-input');name.value=draft.name;name.maxLength=80;name.setAttribute('aria-label','File name');name.oninput=()=>{draft.name=name.value};
  const text=node('textarea','desktop-input');text.value=draft.text;text.maxLength=16384;text.rows=7;text.setAttribute('aria-label','Note content');text.oninput=()=>{draft.text=text.value};
  body.append(node('label','','File name'),name,node('label','','Note content'),text,button('Save text file',()=>{try{state=saveNote(state,editing,draft.name,draft.text);editing=editing??state.nextId-1;persist();switchApp('files')}catch(e){$('desktop-feedback').textContent=e.message}},'primary'));
 }else if(state.active==='settings'){
  const t=node('select','desktop-input'),p=node('select','desktop-input');t.setAttribute('aria-label','Desktop theme');p.setAttribute('aria-label','Resource profile preference');
  for(const v of ['midnight','slate']){const o=node('option','',v);o.value=v;t.append(o)}t.value=state.theme;
  for(const v of ['economy','balanced','performance']){const o=node('option','',v);o.value=v;p.append(o)}p.value=state.profile;
  const apply=()=>{state=settings(state,t.value,p.value);persist();render()};
  body.append(node('label','','Desktop theme'),t,node('label','','Resource profile preference'),p,button('Apply settings',apply,'primary'),node('p','hint','Preferences are local UI settings. They do not change host power or scheduling.'));
 }else{
  body.append(node('p','','Four QUADRA-EDGE engines are available in the simulation lab.'));
  const list=node('div','desktop-engine-list');for(const [name,desc] of [['Binary','Native browser computation'],['Quantum','Classical state-vector simulation'],['Photonic','Classical optical simulation'],['Neuromorphic','Classical spiking simulation']]){const v=node('div','');v.append(node('strong','',name),node('small','',desc));list.append(v)}body.append(list);
  const link=node('a','software-jump','Open adaptive fusion lab');link.href='#fusion-lab';body.append(link,node('p','hint','Resource preference: '+state.profile+' · not a live system telemetry reading'));
 }
}
for(const b of root.querySelectorAll('[data-desktop-app]'))b.onclick=()=>switchApp(b.dataset.desktopApp);
render();
