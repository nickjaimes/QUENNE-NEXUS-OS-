const DEP_FILES=['requirements.txt','package.json'],DEP_MAX=262144;
function dependencyPin(spec,ecosystem){return ecosystem==='Python'?(spec.match(/^==([0-9][0-9A-Za-z.+_-]*)$/)?.[1]??null):(spec.match(/^([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?)$/)?.[1]??null)}
function parseRequirements(text){
 if(typeof text!=='string'||text.length>DEP_MAX)throw Error('Manifest exceeds the inspection limit.');
 const dependencies=[];let manual=0;
 for(const line of text.split(/\r?\n/)){
  const trimmed=line.trim();if(!trimmed||trimmed.startsWith('#'))continue;
  const m=trimmed.match(/^([A-Za-z0-9][A-Za-z0-9._-]{0,99})\s*((?:(?:==|!=|~=|>=|<=|>|<)\s*[0-9][A-Za-z0-9.*+_-]*(?:\s*,\s*(?:==|!=|~=|>=|<=|>|<)\s*[0-9][A-Za-z0-9.*+_-]*)*)?)\s*(?:\s+#.*)?$/);
  if(!m){manual++;continue}
  const spec=m[2].replace(/\s+/g,'');dependencies.push({ecosystem:'Python',name:m[1].toLowerCase().replace(/[-_.]+/g,'-'),scope:'runtime',spec:spec||'Unpinned',exact:dependencyPin(spec,'Python')});
 }
 return {dependencies,manual};
}
function parsePackage(text){
 if(typeof text!=='string'||text.length>DEP_MAX)throw Error('Manifest exceeds the inspection limit.');
 const j=JSON.parse(text);if(!j||typeof j!=='object'||Array.isArray(j))throw Error('Invalid package.json.');
 const dependencies=[];let manual=0;
 for(const [key,scope] of [['dependencies','runtime'],['devDependencies','development'],['optionalDependencies','optional'],['peerDependencies','peer']]){
  const group=j[key];if(group===undefined)continue;if(!group||typeof group!=='object'||Array.isArray(group))throw Error('Invalid dependency section.');
  for(const [name,spec] of Object.entries(group)){
   if(!/^(?:@[a-z0-9._-]+\/)?[a-z0-9][a-z0-9._-]{0,99}$/i.test(name)||typeof spec!=='string'||spec.length>100||!/^(?:[~^<>=*v0-9])[0-9A-Za-z.*^~<>=| +.-]*$/.test(spec)){manual++;continue}
   dependencies.push({ecosystem:'Node.js',name:name.toLowerCase(),scope,spec,exact:dependencyPin(spec,'Node.js')});
  }
 }
 return {dependencies,manual};
}
function detectPinConflicts(rows){
 const groups=new Map();
 for(const r of rows){if(!r.exact)continue;const key=r.ecosystem+':'+r.name;if(!groups.has(key))groups.set(key,new Set());groups.get(key).add(r.exact)}
 return [...groups.entries()].filter(([,pins])=>pins.size>1).map(([name,pins])=>({name,versions:[...pins].sort()}));
}
async function inspectDependencies(assessment,fetcher=fetch,signal){
 if(!assessment||!validRepoName(assessment.name)||!COMPAT_SHA.test(assessment.commit))throw Error('Pinned assessment required.');
 const files=[...new Set(assessment.evidence.flatMap(r=>r.files))].filter(f=>DEP_FILES.includes(f));
 const dependencies=[];let manual=0;
 for(const file of files){
  const url='https://api.github.com/repos/'+COMPAT_OWNER+'/'+encodeURIComponent(assessment.name)+'/contents/'+file+'?ref='+assessment.commit;
  const response=await fetcher(url,{headers:{Accept:'application/vnd.github+json'},credentials:'omit',redirect:'error',cache:'no-store',signal});
  if(!response.ok)throw Error('Manifest request failed: HTTP '+response.status+'.');
  const item=await response.json();
  if(item.type!=='file'||item.path!==file||item.encoding!=='base64'||!Number.isInteger(item.size)||item.size<0||item.size>DEP_MAX||typeof item.content!=='string'||item.content.length>DEP_MAX*2)throw Error('Unsupported manifest response.');
  const raw=Uint8Array.from(atob(item.content.replace(/\s/g,'')),c=>c.charCodeAt(0));
  if(raw.length!==item.size)throw Error('Manifest size mismatch.');
  const text=new TextDecoder('utf-8',{fatal:true}).decode(raw), parsed=file==='requirements.txt'?parseRequirements(text):parsePackage(text);
  dependencies.push(...parsed.dependencies);manual+=parsed.manual;
 }
 return {name:assessment.name,commit:assessment.commit,files,dependencies,manualReviewEntries:manual,conflicts:detectPinConflicts(dependencies),status:'Analysis only; dependency resolution, vulnerability review and installation remain unapproved.'};
}
function runtimePlan(name,commit){
 if(!validRepoName(name)||!COMPAT_SHA.test(commit))throw Error('Pinned repository and commit required.');
 return {name,commit,mode:'empty-python-environment',prepare:['quenne-runtime','prepare',name,commit],select:['quenne-runtime','select',name,commit],packagesInstalled:0,projectExecution:false,securitySandbox:false};
}
function containerPlan(image){
 if(typeof image!=='string'||image.length>300||!/^[a-z0-9][a-z0-9.:-]*\/[a-z0-9][a-z0-9._/-]*@sha256:[0-9a-f]{64}$/.test(image)||image.includes('..')||image.includes('//'))throw Error('Use a fully qualified digest-pinned image, e.g. registry.example/project/image@sha256:…');
 return {mode:'plan-only',argv:['podman','run','--rm','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--userns=keep-id','--pids-limit=128','--memory=512m','--cpus=1',image],requires:['Reviewed image and digest','Rootless Podman','Image already present locally','Explicit human approval'],executed:false};
}
