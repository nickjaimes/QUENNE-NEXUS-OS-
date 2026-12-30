const SYNC_OWNER='nickjaimes', SYNC_TTL=3600000, SYNC_KEY='catalog-sync-v2', SYNC_LIMIT=100;
const validRepoName=n=>typeof n==='string'&&/^[A-Za-z0-9_.-]{1,100}$/.test(n)&&n!=='.'&&n!=='..';
function validCatalogRows(rows){
  if(!Array.isArray(rows)||rows.length>SYNC_LIMIT*100)return false;
  const ids=new Set(),names=new Set();
  return rows.every(r=>{
    if(!r||typeof r.id!=='string'||!/^\d+$/.test(r.id)||!validRepoName(r.name)||!['Archived','Empty','Source available'].includes(r.status)||ids.has(r.id)||names.has(r.name.toLowerCase()))return false;
    ids.add(r.id);names.add(r.name.toLowerCase());return true;
  });
}
function catalogDifference(oldRows,newRows){
  const old=new Map(oldRows.map(r=>[r.id,r])),fresh=new Map(newRows.map(r=>[r.id,r]));
  return {added:newRows.filter(r=>!old.has(r.id)).map(r=>r.name),removed:oldRows.filter(r=>!fresh.has(r.id)).map(r=>r.name),renamed:newRows.filter(r=>old.has(r.id)&&old.get(r.id).name!==r.name).map(r=>({from:old.get(r.id).name,to:r.name}))};
}
async function discoverRepositories(fetcher=fetch,signal){
  const rows=[];
  for(let page=1;page<=SYNC_LIMIT;page++){
    const url='https://api.github.com/users/'+SYNC_OWNER+'/repos?type=owner&sort=full_name&direction=asc&per_page=100&page='+page;
    const response=await fetcher(url,{headers:{Accept:'application/vnd.github+json'},credentials:'omit',redirect:'error',cache:'no-store',signal});
    if(!response.ok){
      if(response.status===403||response.status===429)throw Error('GitHub rate limit or access restriction. Try again later.');
      throw Error('GitHub returned HTTP '+response.status+'.');
    }
    const data=await response.json();
    if(!Array.isArray(data)||data.length>100)throw Error('Invalid GitHub page.');
    for(const r of data){
      if(!r||r.owner?.login?.toLowerCase()!==SYNC_OWNER||r.private!==false||(r.visibility!==undefined&&r.visibility!=='public')||!validRepoName(r.name)||!Number.isSafeInteger(r.id)||r.id<=0||typeof r.archived!=='boolean'||!Number.isFinite(r.size)||r.size<0)throw Error('Unexpected repository record; catalog unchanged.');
      rows.push({id:String(r.id),name:r.name,status:r.archived?'Archived':r.size===0?'Empty':'Source available'});
    }
    if(data.length<100){
      if(!validCatalogRows(rows))throw Error('Duplicate or invalid repository record; catalog unchanged.');
      return rows.sort((a,b)=>a.name.localeCompare(b.name));
    }
  }
  throw Error('Discovery page safety limit reached; catalog unchanged.');
}
function decodeCatalogCache(value,now=Date.now()){
  if(!value||!Number.isFinite(value.syncedAt)||value.syncedAt<=0||value.syncedAt>now+60000||!validCatalogRows(value.rows))return null;
  const changes=value.changes;
  if(!changes||!Array.isArray(changes.added)||!Array.isArray(changes.removed)||!Array.isArray(changes.renamed)||!changes.added.every(validRepoName)||!changes.removed.every(validRepoName)||!changes.renamed.every(x=>x&&validRepoName(x.from)&&validRepoName(x.to)))return null;
  return value;
}
