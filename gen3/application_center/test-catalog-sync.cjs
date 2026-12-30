const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const code=fs.readFileSync(path.join(__dirname,'catalog-sync.js'),'utf8');
const ctx=vm.createContext({});vm.runInContext(code+';globalThis.api={discoverRepositories,catalogDifference,validCatalogRows,decodeCatalogCache}',ctx);
const {discoverRepositories,catalogDifference,validCatalogRows,decodeCatalogCache}=ctx.api;
const row=(id,extra={})=>({id,name:'app-'+id,owner:{login:'nickjaimes'},private:false,visibility:'public',archived:false,size:1,...extra});
const resp=data=>({ok:true,json:async()=>data});
test('pagination includes second page and uses no credentials',async()=>{
 let calls=[];const rows=await discoverRepositories(async(url,opts)=>{calls.push([url,opts.credentials]);return resp(calls.length===1?Array.from({length:100},(_,i)=>row(i+1)):[row(101)])});assert.equal(rows.length,101);assert.equal(calls.length,2);assert.equal(calls[0][1],'omit');
});
test('empty response is valid',async()=>assert.equal((await discoverRepositories(async()=>resp([]))).length,0));
test('private record rejected',async()=>assert.rejects(discoverRepositories(async()=>resp([row(1,{private:true})]))));
test('foreign owner rejected',async()=>assert.rejects(discoverRepositories(async()=>resp([row(1,{owner:{login:'other'}})]))));
test('duplicate rejected',async()=>assert.rejects(discoverRepositories(async()=>resp([row(1),row(1)]))));
test('incomplete pagination rejected',async()=>{let n=0;await assert.rejects(discoverRepositories(async()=>++n===1?resp(Array.from({length:100},(_,i)=>row(i+1))):{ok:false,status:429}),/rate limit/);});
test('rename by stable id and add/remove',()=>{const old=[{id:'1',name:'A'},{id:'2',name:'B'}],fresh=[{id:'1',name:'AA'},{id:'3',name:'C'}];assert.deepEqual(JSON.parse(JSON.stringify(catalogDifference(old,fresh))),{added:['C'],removed:['B'],renamed:[{from:'A',to:'AA'}]});});
test('invalid path names rejected',async()=>assert.rejects(discoverRepositories(async()=>resp([row(1,{name:'../bad'})]))));
test('cache validation',()=>{const rows=[{id:'1',name:'A',status:'Source available'}];assert(validCatalogRows(rows));assert(decodeCatalogCache({syncedAt:1000,rows,changes:{added:[],removed:[],renamed:[]}},1000));assert.equal(decodeCatalogCache({syncedAt:1000,rows:[...rows,...rows]},1000),null);});
