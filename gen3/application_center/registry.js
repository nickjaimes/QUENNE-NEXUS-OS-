const REGISTRY_SCHEMA='quenne-official-register-v1';
const REGISTRY_KINDS=['Unknown','Web','Linux','Python','Node.js','Container','Research','Other'];
function validateRegister(value){
  if(!value||value.schema!==REGISTRY_SCHEMA||!Array.isArray(value.records)||value.records.length>10000)throw Error('Expected quenne-official-register-v1 with up to 10,000 records.');
  const seen=new Set();
  const records=value.records.map(r=>{
    if(!r||!Number.isInteger(r.number)||r.number<1||r.number>999999||seen.has(r.number)||typeof r.title!=='string'||!r.title.trim()||Array.from(r.title.trim()).length>200||/[\u0000-\u001f\u007f]/.test(r.title)||!REGISTRY_KINDS.includes(r.kind??'Unknown')||(r.repositoryId!=null&&(typeof r.repositoryId!=='string'||!/^[1-9][0-9]{0,23}$/.test(r.repositoryId))))throw Error('Invalid or duplicate official number, title, kind, or repository ID.');
    seen.add(r.number);return {number:r.number,title:r.title.trim(),kind:r.kind??'Unknown',repositoryId:r.repositoryId??null};
  }).sort((a,b)=>a.number-b.number);
  return {schema:REGISTRY_SCHEMA,records};
}
function reconcileRegistry(register,repos){
  const records=validateRegister(register).records, byId=new Map(repos.map(r=>[r.id,r]));
  return records.map(r=>{const repo=byId.get(r.repositoryId);return {...r,mapping:repo?'Mapped public repository':r.repositoryId?'Not in public catalog':'Unmapped',repository:repo?.name??null,sourceStatus:repo?.status??null}});
}
function validLaunchImage(image){return typeof image==='string'&&image.length<=300&&/^[a-z0-9][a-z0-9.:-]*\/[a-z0-9][a-z0-9._/-]*@sha256:[0-9a-f]{64}$/.test(image)&&!image.includes('..')&&!image.includes('//')&&(/[.:]/.test(image.split('/')[0])||image.split('/')[0]==='localhost')}
if(typeof module!=='undefined')module.exports={validateRegister,reconcileRegistry,validLaunchImage};
