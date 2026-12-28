export function findApps(catalog, query='', category='All', manager='apt'){
 const term=query.trim().toLowerCase();
 return catalog.filter(a=>(category==='All'||a.category===category)&&a[manager]&&[a.name,a.category,a.description,a[manager]].join(' ').toLowerCase().includes(term));
}
export function commandFor(app, manager){
 if(manager==='apt' && /^[a-z0-9][a-z0-9+.-]*$/.test(app.apt)) return 'sudo apt-get install -- '+app.apt;
 if(manager==='flatpak' && typeof app.flatpak==='string' && /^[A-Za-z0-9]+(?:\.[A-Za-z0-9_-]+){2,}$/.test(app.flatpak)) return 'flatpak install --user flathub '+app.flatpak;
 throw new Error('Unsupported package source');
}
export function buildPlan(catalog, selection){
 const seen=new Set();
 return selection.map(({id,manager})=>{
  const app=catalog.find(a=>a.id===id);
  if(!app||seen.has(id)) throw new Error('Invalid or duplicate app');
  seen.add(id);
  return {id,name:app.name,manager,command:commandFor(app,manager),profile:app.profile};
 });
}
