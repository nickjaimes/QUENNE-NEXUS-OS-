const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const ctx=vm.createContext({});vm.runInContext(['catalog-sync.js','compatibility.js'].map(f=>fs.readFileSync(path.join(__dirname,f),'utf8')).join('\n')+';globalThis.api={assessRepo,assessTree,secureAptPlan}',ctx);
const {assessRepo,assessTree,secureAptPlan}=ctx.api;const sha='a'.repeat(40),tree='b'.repeat(40);
function fetcher(extra={}){
 return async(url,options)=>({ok:true,json:async()=>url.includes('/git/trees/')?{sha:tree,truncated:false,tree:[{path:'package.json',type:'blob'}],...extra.tree}:url.includes('/commits/')?{sha,commit:{tree:{sha:tree}},...extra.commit}:{name:'demo',owner:{login:'nickjaimes'},private:false,default_branch:'main',...extra.repo}});
}
test('pinned evidence never approves install',async()=>{const r=await assessRepo('demo',fetcher());assert.equal(r.commit,sha);assert.equal(r.evidence[0].runtime,'Node.js');assert.equal(r.installation,'Blocked pending review')});
test('reject private',async()=>assert.rejects(assessRepo('demo',fetcher({repo:{private:true}}))));
test('reject mismatched tree',async()=>assert.rejects(assessRepo('demo',fetcher({tree:{sha:'c'.repeat(40)}}))));
test('reject incomplete tree',async()=>assert.rejects(assessRepo('demo',fetcher({tree:{truncated:true}}))));
test('reject path injection',async()=>assert.rejects(assessRepo('../other',fetcher())));
test('multi runtime and license clues',()=>{const r=assessTree([{path:'pyproject.toml',type:'blob'},{path:'Cargo.toml',type:'blob'},{path:'LICENSE',type:'blob'}]);assert.equal(r.evidence.length,2);assert.equal(r.license[0],'LICENSE');assert.equal(r.linuxCompatibility,'Not tested')});
test('symlink and unrecognized roots not considered',()=>assert.equal(assessTree([{path:'package.json',type:'blob',mode:'120000'},{path:'src/go.mod',type:'blob'}]).evidence.length,0));
test('safe curated plan',()=>{const p=secureAptPlan('git',[{id:'git',name:'Git',manager:'apt',command:'sudo apt-get install -- git'}]);assert(p.simulation.includes('--no-remove'));assert(p.simulation.includes('APT::Get::AllowUnauthenticated=false'));assert.equal(p.githubExecution,false)});
test('unknown and shell injection rejected',()=>{assert.throws(()=>secureAptPlan('git',[]));assert.throws(()=>secureAptPlan('git',[{id:'git',manager:'apt',command:'sudo apt-get install -- git; sh'}]))});
