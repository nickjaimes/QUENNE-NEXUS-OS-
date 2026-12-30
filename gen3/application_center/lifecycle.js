const LIFE_WORKLOADS=['general','ai','graphics','quantum','optical','sensing'];
const isPct=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=100;
const isBytes=v=>Number.isSafeInteger(v)&&v>=0;
function lifecycleRecommend(cpu,memory,disk,workload){
 if(!LIFE_WORKLOADS.includes(workload)||![cpu,memory,disk].every(isPct))throw Error('Valid percentages and workload required.');
 const pressure=[];
 if(cpu>=85)pressure.push('High CPU utilization');
 if(memory>=85)pressure.push('High memory utilization');
 if(disk>=90)pressure.push('High storage utilization');
 const profile=pressure.length?'Constrained':Math.max(cpu,memory,disk)<60?'Headroom for benchmarking':'Balanced';
 const suggestions=[];if(cpu>=85)suggestions.push('CPU: reduce discretionary concurrency.');if(memory>=85)suggestions.push('Memory: postpone memory-heavy workloads.');if(disk>=90)suggestions.push('Storage: defer new runtime creation; review old versions manually.');if(!suggestions.length)suggestions.push('Keep current limits until a workload-specific benchmark is reviewed.');
 const routes={general:'Binary / CPU baseline',ai:'Binary baseline; evaluate available GPU/NPU separately',graphics:'Binary baseline; evaluate verified GPU support',quantum:'Classical simulator only unless an external QPU is verified',optical:'Photonic model/simulation only unless hardware is verified',sensing:'Binary baseline; evaluate verified low-power accelerator'};
 return {policy:'advisory-only',pressure,action:pressure.length?'Review limits and defer nonessential workloads':'Use existing resource limits; benchmark before increasing concurrency',route:routes[workload],profile,suggestions,automaticChanges:false};
}
function validateLifecycleImport(j){
 if(!j||typeof j!=='object')throw Error('Invalid JSON report.');
 if(j.schema==='quenne-resource-sample-v1'){
  if(j.source!=='linux-local'||!Number.isFinite(j.sampledAt)||j.sampledAt<=0||!Number.isFinite(j.sampleWindowSeconds)||j.sampleWindowSeconds<=0||!isPct(j.cpuUsedPercent)||!isPct(j.memory?.usedPercent)||!isPct(j.storage?.usedPercent)||!isBytes(j.memory.totalBytes)||!isBytes(j.memory.availableBytes)||j.memory.availableBytes>j.memory.totalBytes||!isBytes(j.storage.totalBytes)||!isBytes(j.storage.freeBytes)||j.storage.freeBytes>j.storage.totalBytes)throw Error('Invalid resource measurements.');
  const p=j.process;
  if(p!==null&&(!p||!Number.isSafeInteger(p.pid)||p.pid<=0||!Number.isFinite(p.cpuPercentOneCore)||p.cpuPercentOneCore<0||!isBytes(p.rssBytes)))throw Error('Invalid process sample.');
  return {kind:'sample',data:j};
 }
 if(j.schema==='quenne-runtime-lifecycle-v1'){
  if(!validRepoName(j.name)||!(j.selectedCommit===null||typeof j.selectedCommit==='string'&&COMPAT_SHA.test(j.selectedCommit))||!Array.isArray(j.versions)||j.versions.length>10000)throw Error('Invalid lifecycle report.');
  const seen=new Set();
  for(const r of j.versions){
   if(!r||typeof r.commit!=='string'||!COMPAT_SHA.test(r.commit)||seen.has(r.commit)||!['prepared','selected','incomplete'].includes(r.state)||!['prepared','incomplete'].includes(r.recordHealth)||r.running!==null)throw Error('Invalid runtime version.');
   if((r.state==='selected')!==(r.commit===j.selectedCommit)||(r.state==='incomplete')!==(r.recordHealth==='incomplete'))throw Error('Inconsistent runtime state.');
   seen.add(r.commit);
  }
  if(j.selectedCommit!==null&&!seen.has(j.selectedCommit))throw Error('Selected runtime missing.');
  return {kind:'runtimes',data:j};
 }
 if(j.schema==='quenne-update-review-v1'){
  if(!validRepoName(j.name)||!(j.selectedCommit===null||typeof j.selectedCommit==='string'&&COMPAT_SHA.test(j.selectedCommit))||typeof j.observedCommit!=='string'||!COMPAT_SHA.test(j.observedCommit)||j.approved!==false||j.installed!==false)throw Error('Invalid update review.');
  return {kind:'updates',data:j};
 }
 throw Error('Unsupported report schema.');
}
function updateComparison(baseline,observed){
 if(typeof baseline!=='string'||!COMPAT_SHA.test(baseline)||typeof observed!=='string'||!COMPAT_SHA.test(observed))throw Error('Two full commit hashes required.');
 return {status:baseline===observed?'Same commit':'Different commit; review required',approved:false,installed:false};
}
function lifecyclePage(){
 return '<section class="panel apps-intro"><div class="label">QUENNE NEXUS OS · PHASE V</div><h2>Application lifecycle & resources</h2><p>Review local runtime health, measured resource pressure and candidate updates before changing your workload or installing anything.</p><div class="actions"><button id="lifeOpenApps">Application Center</button></div></section><section class="panel"><h2>Resource dashboard</h2><p>Import a Linux sample exported by <code>quenne-lifecycle sample</code>, or enter a hypothetical scenario below. The browser cannot measure your Linux host.</p><label for="lifeFile">Import local report (JSON, up to 1 MB)</label><input type="file" accept=".json,application/json" id="lifeFile"><p id="lifeFileStatus" role="status"></p><div class="software-tools"><div><label for="lifeWorkload">Workload</label><select id="lifeWorkload">'+LIFE_WORKLOADS.map(x=>'<option>'+x+'</option>').join('')+'</select></div><div><label for="lifeMode">Assessment mode</label><select id="lifeMode"><option value="scenario">Hypothetical scenario</option><option value="import" disabled>Imported Linux sample</option></select></div></div><div id="lifeInputs" class="app-counts"><div><label for="lifeCpu">CPU used (%)</label><input id="lifeCpu" type="number" min="0" max="100" value="30"></div><div><label for="lifeMem">Memory used (%)</label><input id="lifeMem" type="number" min="0" max="100" value="40"></div><div><label for="lifeDisk">Storage used (%)</label><input id="lifeDisk" type="number" min="0" max="100" value="50"></div></div><div id="lifeMetrics" class="app-counts"></div><div id="lifeRecommendation" role="status"></div><button id="lifeExport">Export advisory report</button></section><section class="panel"><h2>Runtime lifecycle records</h2><p>Import <code>quenne-lifecycle runtimes REPOSITORY</code> output to review prepared, selected and incomplete records. Record health does not prove execution health.</p><div id="lifeVersions"><p>No runtime report imported.</p></div></section><section class="panel"><h2>Update review</h2><p>Compare a selected or previously reviewed commit with the public repository default branch. Different does not necessarily mean newer or safe.</p><label for="lifeRepo">Public repository name</label><input id="lifeRepo" placeholder="QUENNE-NEXUS-OS-"><label for="lifeBaseline">Selected or reviewed commit (40 hex characters)</label><input id="lifeBaseline" placeholder="Full commit SHA"><div class="actions"><button id="lifeCheckUpdate">Check public commit</button><button id="lifeUpdateExport" disabled>Export update review</button></div><div id="lifeUpdateResult" role="status"><p>No update checked.</p></div></section>';
}
function wireLifecycle(){
 const root=$('lifeMetrics');let imported=null,advisory=null,update=null;
 $('lifeOpenApps').onclick=()=>navigate('application-center');
 function draw(){
  const measured=$('lifeMode').value==='import'&&imported;
  const vals=measured?[imported.cpuUsedPercent,imported.memory.usedPercent,imported.storage.usedPercent]:['lifeCpu','lifeMem','lifeDisk'].map(id=>$(id).value.trim()===''?NaN:Number($(id).value));
  $('lifeInputs').style.display=measured?'none':'grid';
  try{
   const r=lifecycleRecommend(...vals,$('lifeWorkload').value);
   advisory={schema:'quenne-resource-advisory-v1',source:measured?'imported-unverified-linux-report':'hypothetical',cpu:vals[0],memory:vals[1],storage:vals[2],workload:$('lifeWorkload').value,recommendation:r};
   $('lifeMetrics').innerHTML=['CPU','Memory','Storage'].map((label,i)=>'<div><strong>'+vals[i].toFixed(1)+'%</strong><span>'+label+' used</span></div>').join('');
   const details=measured?'<p>Imported measurement (file provenance not authenticated) · '+esc(new Date(imported.sampledAt*1000).toLocaleString())+' · '+esc(imported.sampleWindowSeconds)+'s sample.</p>'+(imported.process?'<p>PID '+esc(imported.process.pid)+' · '+esc(imported.process.cpuPercentOneCore)+'% of one CPU core · '+(imported.process.rssBytes/1048576).toFixed(1)+' MiB RSS</p>':'<p>No process measurement included.</p>'):'<p>Hypothetical values only — not live telemetry.</p>';
   $('lifeRecommendation').innerHTML=details+'<p><strong>'+esc(r.pressure.join(' · ')||'No configured pressure threshold exceeded')+'</strong></p><p>'+esc(r.action)+'</p><p>Adaptive profile: '+esc(r.profile)+'</p><ul>'+r.suggestions.map(s=>'<li>'+esc(s)+'</li>').join('')+'</ul><p>QUADRA-EDGE advisory: '+esc(r.route)+'</p><p>No automatic resource or hardware changes.</p>';
   $('lifeExport').disabled=false;
  }catch(e){advisory=null;$('lifeMetrics').textContent='';$('lifeRecommendation').textContent=e.message;$('lifeExport').disabled=true}
 }
 function renderUpdate(r){
  update=r;$('lifeUpdateExport').disabled=false;
  const status=r.selectedCommit?updateComparison(r.selectedCommit,r.observedCommit).status:'No selected version';
  $('lifeUpdateResult').innerHTML='<p><strong>'+esc(status)+'</strong></p><p>Observed commit: <code>'+esc(r.observedCommit)+'</code></p><p>Neither update approval nor installation is granted.</p>';
 }
 $('lifeFile').onchange=async()=>{
  const file=$('lifeFile').files[0];if(!file)return;
  try{
   if(file.size>1048576)throw Error('Report exceeds 1 MB.');
   const r=validateLifecycleImport(JSON.parse(await file.text()));if($('lifeMetrics')!==root)return;
   if(r.kind==='sample'){imported=r.data;$('lifeMode').options[1].disabled=false;$('lifeMode').value='import';draw()}
   else if(r.kind==='runtimes'){
    const d=r.data;$('lifeVersions').innerHTML='<p><strong>'+esc(d.name)+'</strong> · '+d.versions.length+' version records</p><div class="repo-list">'+d.versions.map(v=>'<div class="repo-row"><strong>'+esc(v.commit.slice(0,12))+'</strong><span>'+esc(v.state)+' · '+esc(v.recordHealth)+'</span></div>').join('')+'</div>';
    $('lifeRepo').value=d.name;$('lifeBaseline').value=d.selectedCommit||'';
   }else{const d=r.data;$('lifeRepo').value=d.name;$('lifeBaseline').value=d.selectedCommit||'';renderUpdate(d)}
   $('lifeFileStatus').textContent='Report parsed locally; nothing uploaded.';
  }catch(e){if($('lifeMetrics')===root)$('lifeFileStatus').textContent=e.message}
 };
 $('lifeExport').onclick=()=>{if(advisory)download('quenne-resource-advisory.json',advisory)};
 for(const id of ['lifeMode','lifeWorkload','lifeCpu','lifeMem','lifeDisk'])$(id).oninput=draw;
 $('lifeCheckUpdate').onclick=async()=>{
  const name=$('lifeRepo').value.trim(),baseline=$('lifeBaseline').value.trim();
  if(!validRepoName(name)||!COMPAT_SHA.test(baseline)){$('lifeUpdateResult').textContent='Enter a repository name and full commit SHA.';return}
  update=null;$('lifeUpdateExport').disabled=true;$('lifeCheckUpdate').disabled=true;$('lifeUpdateResult').textContent='Checking pinned public source…';
  const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),30000);
  try{const a=await assessRepo(name,fetch,ctrl.signal);if($('lifeMetrics')!==root)return;renderUpdate({schema:'quenne-update-review-v1',name:a.name,selectedCommit:baseline,observedCommit:a.commit,approved:false,installed:false})}
  catch(e){if($('lifeMetrics')===root)$('lifeUpdateResult').textContent='Update review unavailable: '+e.message}
  finally{clearTimeout(timer);if($('lifeMetrics')===root)$('lifeCheckUpdate').disabled=false}
 };
 $('lifeUpdateExport').onclick=()=>{if(update)download('quenne-update-review.json',update)};
 draw();
}
