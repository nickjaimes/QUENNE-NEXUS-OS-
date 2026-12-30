const COMPAT_OWNER='nickjaimes';
const COMPAT_SHA=/^[0-9a-f]{40}$/;
const COMPAT_RULES=[
 ['Python',['pyproject.toml','requirements.txt','setup.py','setup.cfg','Pipfile','poetry.lock']],
 ['Node.js',['package.json','package-lock.json','pnpm-lock.yaml','yarn.lock']],
 ['Rust',['Cargo.toml','Cargo.lock']],
 ['Go',['go.mod','go.sum']],
 ['JVM',['pom.xml','build.gradle','build.gradle.kts']],
 ['Container',['Dockerfile','compose.yaml','docker-compose.yml']],
 ['Static web',['index.html']],
 ['Debian packaging',['debian']],
 ['Native build',['CMakeLists.txt','Makefile','meson.build']]
];
function assessTree(entries){
 if(!Array.isArray(entries)||entries.length>100000)throw Error('Invalid repository tree.');
 const names=new Set(entries.filter(x=>x&&typeof x.path==='string'&&((x.type==='blob'&&x.mode!=='120000'&&x.path!=='debian')||(x.type==='tree'&&x.path==='debian'))).map(x=>x.path));
 const evidence=COMPAT_RULES.map(([runtime,files])=>({runtime,files:files.filter(f=>names.has(f))})).filter(x=>x.files.length);
 const license=['LICENSE','LICENSE.md','LICENSE.txt','COPYING'].filter(f=>names.has(f));
 return {evidence,license,classification:evidence.length?'Runtime evidence detected':'No recognized root runtime markers',linuxCompatibility:'Not tested',installation:'Blocked pending review',scope:'Root tree only; manifests are evidence, not validated dependencies.'};
}
async function assessRepo(name, fetcher=fetch, signal){
 if(!validRepoName(name))throw Error('Invalid repository name.');
 const base='https://api.github.com/repos/'+COMPAT_OWNER+'/'+encodeURIComponent(name);
 async function get(suffix=''){
   const r=await fetcher(base+suffix,{headers:{Accept:'application/vnd.github+json'},credentials:'omit',redirect:'error',cache:'no-store',signal});
   if(!r.ok)throw Error('GitHub HTTP '+r.status+'; assessment unavailable.');
   return r.json();
 }
 const r=await get();
 if(r.private!==false||(r.visibility!==undefined&&r.visibility!=='public')||r.owner?.login?.toLowerCase()!==COMPAT_OWNER||r.name?.toLowerCase()!==name.toLowerCase()||typeof r.default_branch!=='string'||!r.default_branch||r.default_branch.length>250)throw Error('Not a validated public repository.');
 const c=await get('/commits/'+encodeURIComponent(r.default_branch));
 const treeSha=c.commit?.tree?.sha;
 if(!COMPAT_SHA.test(c.sha)||!COMPAT_SHA.test(treeSha))throw Error('Commit evidence invalid.');
 const tree=await get('/git/trees/'+treeSha);
 if(tree.sha!==treeSha||tree.truncated!==false)throw Error('Incomplete or mismatched repository tree.');
 return {name:r.name,commit:c.sha,tree:treeSha,archived:r.archived===true,...assessTree(tree.tree)};
}
const APT_GATES=['--no-remove','-o','APT::Get::AllowUnauthenticated=false','-o','Acquire::AllowInsecureRepositories=false','-o','Acquire::AllowDowngradeToInsecureRepositories=false','-o','APT::Get::allow-Downgrades=false','-o','APT::Get::allow-Change-Held-Packages=false','-o','APT::Get::allow-Remove-Essential=false','-o','APT::Get::Assume-Yes=false','-o','APT::Get::force-yes=false'];
function secureAptPlan(id,apps=SOFTWARE_PLAN.applications){
 const a=apps.find(x=>x.id===id),match=a?.command?.match(/^sudo apt-get install -- ([a-z0-9][a-z0-9+.-]*)$/);
 if(!a||a.manager!=='apt'||!match||!/^[a-z0-9-]+$/.test(a.id))throw Error('Package not in curated APT catalog.');
 const plan=['apt-get','-s',...APT_GATES,'install','--',match[1]];
 return {id:a.id,name:a.name,package:match[1],mode:'plan-only',simulation:plan,nativeInstall:['quenne-secure-install','install',a.id],requires:['Debian-compatible Linux','Reviewed trusted APT sources','Successful local simulation','Interactive typed approval','APT confirmation'],githubExecution:false};
}
