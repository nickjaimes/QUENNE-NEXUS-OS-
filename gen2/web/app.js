"use strict";
const $=id=>document.getElementById(id);
let token="", active=false, pending=null, selected=null, generation=0, inFlight=false, proposing=false, reviewing=false;
const fmt=n=>typeof n==="number"&&Number.isFinite(n)?n.toFixed(1)+"%":"Unavailable";
const gib=n=>typeof n==="number"&&Number.isFinite(n)?(n/2**30).toFixed(1)+" GiB":"Unavailable";
const set=(id,value)=>{$(id).textContent=value;};
const notice=t=>set("notice",t);
async function api(path,body){
  const opts={headers:{Authorization:"Bearer "+token},signal:AbortSignal.timeout(8000)};
  if(body!==undefined){opts.method="POST";opts.headers["Content-Type"]="application/json";opts.body=JSON.stringify(body)}
  const r=await fetch("/api/v2/"+path,opts);
  const j=await r.json();
  if(!r.ok){throw Error(j.error||"Request failed ("+r.status+")")}
  return j;
}
function trade(id,v){const p=$(id);if(typeof v==="number"&&Number.isFinite(v))p.value=v;else p.removeAttribute("value")}
function telemetry(t){
  set("machine",t.platform+" · "+t.architecture);
  set("updated","Sample: "+new Date(t.observed_at*1000).toLocaleTimeString());
  set("cpu",fmt(t.cpu_percent));trade("cpuBar",t.cpu_percent);set("cores",(t.logical_cpus??"Unknown")+" logical CPUs");
  set("ram",fmt(t.memory.used_percent));trade("ramBar",t.memory.used_percent);set("ramTotal",gib(t.memory.total_bytes)+" total");
  set("disk",fmt(t.disk.used_percent));trade("diskBar",t.disk.used_percent);set("diskTotal",gib(t.disk.free_bytes)+" free");
  set("procs",t.process_count??"Unavailable");
  set("uptime",t.uptime_seconds==null?"Uptime unavailable":"Host uptime · "+Math.floor(t.uptime_seconds/60)+" min");
  set("temp",t.temperatures.length?t.temperatures.map(s=>s.sensor+": "+s.celsius+" °C").join(" · "):"No readable thermal sensors reported.");
}
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
function btn(label,fn){const b=el("button",label);b.type="button";b.addEventListener("click",()=>run(fn));return b}
function records(id,items,make,empty){const root=$(id);root.replaceChildren();if(!items.length)root.append(el("p",empty));else items.forEach(j=>root.append(make(j)))}
function renderJobs(jobs){
  records("jobs",jobs,j=>{const row=el("div",undefined,"record");const info=el("div",j.summary);info.append(el("small",j.state+" · "+j.id.slice(0,8)));
    const controls=el("div",undefined,"actions");
    controls.append(btn("Inspect",async()=>{selected=j.id;await inspect()}));
    if(["PROPOSED","QUEUED","RUNNING","CANCEL_REQUESTED"].includes(j.state))controls.append(btn("Cancel",async()=>{await api("jobs/"+j.id+"/cancel",{});if(pending?.job.id===j.id)clearProposal();await refresh()}));
    row.append(info,controls);return row},"No jobs yet.");
}
function renderAudit(events){
  records("audit",events,x=>{const row=el("div",undefined,"record");row.append(el("span",x.event+(x.operation?" · "+x.operation:"")),el("small",new Date(x.time*1000).toLocaleTimeString()));return row},"No events yet.")
}
async function inspect(){if(!selected||!active)return;const id=selected,g=generation;const job=await api("jobs/"+id);if(active&&g===generation&&id===selected)set("result",JSON.stringify(job,null,2))}
async function refresh(){
  if(!active||inFlight)return;
  inFlight=true;const g=generation;
  try {
    const [t,j,a,ad,h,c,m,hw,w]=await Promise.all([api("telemetry"),api("jobs"),api("audit"),api("adaptive"),api("health"),api("checkpoints"),api("mesh"),api("hardware"),api("watchdog")]);
    if(g!==generation||!active)return;
    telemetry(t);renderJobs(j.jobs);renderAudit(a.events);renderAdaptive(ad);renderHealth(h,c,a.durable);renderMesh(m);renderHardware(hw);renderWatchdog(w);
    if(pending&&!reviewing){const state=j.jobs.find(x=>x.id===pending.job.id)?.state;if(state&&state!=="PROPOSED")clearProposal()}
    if(selected)await inspect();
  } finally {inFlight=false}
}
function renderWatchdog(w){
  set("watchdogStatus",(w.monitor_alive?"Monitoring":"Monitor unavailable")+" · "+w.sample_count+" / 60 samples · advisory only");
  set("watchdogTrends",Object.entries(w.forecasts).map(([k,v])=>k.replace("_percent","")+": "+fmt(v.projected_30s_percent)+" in 30s (heuristic)").join(" · ")||"No usable rising trend.");
  records("watchdogAlerts",w.alerts,a=>{const row=el("div",undefined,"record");const info=el("div",a.severity.toUpperCase()+" · "+a.code);info.append(el("small",a.recommendation));row.append(info);return row},"No active advisories.");
}
function renderHardware(h){
  const k=h.kernel_device_candidates||{};
  const hints=Object.entries(k).map(([key,names])=>key+": "+names.length).join(" · ");
  set("hwCpus",h.logical_cpus??"Unavailable");
  set("hwDisplay",h.pci_candidates.filter(x=>x.kind==="display_candidate").length);
  set("hwAccel",h.pci_candidates.filter(x=>x.kind==="accelerator_candidate").length);
  set("hwPower",typeof h.package_power_w==="number"?h.package_power_w.toFixed(2)+" W":"Unavailable");
  set("hwDevices",(h.pci_candidates.length?h.pci_candidates.map(x=>x.kind+" "+x.vendor+":"+x.device).join(" · "):"No readable PCI display or accelerator candidates.")+(hints?" · Kernel hints: "+hints:""));
}
function renderMesh(m){
  set("meshBadge",m.enabled?"Enrolled nodes":"Disabled");
  $("meshDiscover").disabled=!m.enabled;
  $("meshSubmit").disabled=!m.enabled;
  $("meshModelSubmit").disabled=!m.enabled||!m.nodes.some(n=>n.online&&Object.keys(n.model_profiles||{}).length);
  records("meshNodes",m.nodes,n=>{
    const row=el("div",undefined,"record");const info=el("div",n.id+" · "+(n.online===null?"Not checked":n.online?"Authenticated":"Unavailable"));
    info.append(el("small",n.online?"CPU "+fmt(n.cpu_percent)+" · "+gib(n.available_memory_bytes)+" available · "+(n.busy?"Busy":"Idle"):"No authenticated telemetry"));
    if(n.online)info.append(el("small",Object.keys(n.model_profiles||{}).length+" eligible model profiles · "+(n.pci_candidate_count??0)+" PCI candidates · "+(typeof n.package_power_w==="number"?n.package_power_w.toFixed(1)+" W package":"Power unavailable")));
    row.append(info,el("small",n.observed_at?new Date(n.observed_at*1000).toLocaleTimeString():"Not discovered"));return row
  },m.enabled?"No enrolled nodes.":"Configure --mesh-config to enable.");
}
function renderHealth(h,c,durable){
  set("workerHealth",h.worker_alive?"Online":"Offline");
  set("journalHealth",h.storage_fault?"Fault":h.durable?"SQLite":"Volatile");
  set("recovered",h.recovered_interrupted);
  set("cooldown",h.model_cooldown_seconds>0?Math.ceil(h.model_cooldown_seconds)+"s":"Ready");
  set("healthBadge",h.accepting_work?"Accepting proposals":"Degraded");
  $("healthBadge").classList.toggle("offline",!h.accepting_work);
  set("auditMode",durable?"Persistent":"Session only");
  set("healthMessage",h.storage_fault?"Journal fault: new work blocked. Investigate storage and restart.":!h.worker_alive?"Worker unavailable. Restart after investigating.":h.model_cooldown_seconds>0?"Model execution deferred after repeated backend failures; no automatic retries.":"Fixed CPU tasks use fresh Linux subprocesses. Interrupted jobs require new approval.");
  records("checkpoints",c.checkpoints,x=>{const row=el("div",undefined,"record");const info=el("div",x.operation+" · "+x.state);info.append(el("small",x.job_id.slice(0,8)));row.append(info,el("small",new Date(x.updated*1000).toLocaleString()));return row},c.durable?"No checkpoints recorded.":"Persistent checkpoints unavailable.");
}
function renderAdaptive(ad){
  const count=Object.keys(ad.profiles).length;
  set("queueDepth",ad.queue_depth+" / "+ad.queue_capacity);set("running",ad.running);
  set("pendingCount",ad.pending);set("profileCount",count);
  $("adaptiveSubmit").disabled=!count;
  set("profileStatus",count?count+" profile(s) configured; installed inventory checked at planning time.":"Configure --model-profiles and --allow-model to enable adaptive inference.");
}
function clearProposal(){pending=null;$("proposal").hidden=true;set("proposalData","")}
async function propose(operation,parameters,kind=null){
  if(pending||proposing||reviewing)throw Error("Resolve the existing proposal first.");
  proposing=true;const g=generation;try{
  const result=kind?await api("plan",{kind,request:parameters}):{job:await api("jobs",{operation,parameters}),parameters};
  const job=result.job;parameters=result.parameters;operation=job.operation;
  if(g!==generation||!active)return;
  pending={job,parameters};$("proposal").hidden=false;$("replan").hidden=!["mesh_cpu_trial","mesh_model_chat"].includes(job.operation);
  set("proposalData",JSON.stringify({operation,parameters,digest:job.digest,expires:new Date(job.expires_at*1000).toLocaleTimeString()},null,2));
  $("proposal").scrollIntoView({behavior:"smooth",block:"nearest"});
  notice("Proposal created. Nothing runs until you approve.");await refresh();
  }finally{proposing=false}
}
async function models(){
  const list=$("models");list.replaceChildren();list.disabled=true;$("prompt").disabled=true;$("chatSubmit").disabled=true;$("modelBenchmark").disabled=true;
  try{const j=await api("models");
    for(const name of j.models){const o=el("option",name);o.value=name;list.append(o)}
    set("modelStatus",j.models.length?j.models.length+" explicitly allowlisted installed model(s). Offline status is unverified.":"No allowlisted installed models. Start the local backend and use --allow-model.");
    if(j.models.length){list.disabled=false;$("prompt").disabled=false;$("chatSubmit").disabled=false;$("modelBenchmark").disabled=false}
  }catch(e){set("modelStatus",e.message)}
}
async function run(fn){try{await fn()}catch(e){notice(e.message||"Request failed.")}}
$("connect").addEventListener("submit",e=>{e.preventDefault();run(async()=>{
  token=$("token").value.trim();$("token").value="";set("loginStatus","Connecting…");
  try{const s=await api("status");active=true;generation++;$("login").hidden=true;$("workspace").hidden=false;set("connection","Local session");$("connection").classList.remove("offline");set("modelStatus",s.ollama_enabled?"Loading allowlisted models…":"Ollama disabled at startup.");notice("Connected.");await refresh();await models()}
  catch(err){$("disconnect").click();set("loginStatus",err.message)}
})});
$("disconnect").onclick=()=>{active=false;generation++;token="";selected=null;clearProposal();$("workspace").hidden=true;$("login").hidden=false;set("connection","Disconnected");$("connection").classList.add("offline");set("loginStatus","");set("result","Select a job to inspect its recorded state.");$("prompt").value="";$("adaptivePrompt").value="";$("meshPrompt").value="";notice("Disconnected from this tab. The local server may still be running.");};
$("refresh").onclick=()=>run(refresh);$("jobsRefresh").onclick=()=>run(refresh);$("modelsRefresh").onclick=()=>run(models);
$("benchmark").onsubmit=e=>{e.preventDefault();run(()=>propose("cpu_trial",{milliseconds:Number($("ms").value)}))};
$("meshDiscover").onclick=()=>run(async()=>{const g=generation;$("meshDiscover").disabled=true;try{const m=await api("mesh/discover",{});if(active&&g===generation)renderMesh(m)}finally{if(active&&g===generation)$("meshDiscover").disabled=false}});
$("meshTrial").onsubmit=e=>{e.preventDefault();run(()=>propose(null,{milliseconds:Number($("meshMs").value)},"mesh_cpu"))};
$("meshModel").onsubmit=e=>{e.preventDefault();run(async()=>{const prompt=$("meshPrompt").value.trim();if(!prompt)throw Error("Enter a prompt.");await propose(null,{strategy:$("meshStrategy").value,prompt},"mesh_model");$("meshPrompt").value=""})};
$("quadraDemo").onclick=()=>run(()=>propose("quadra_demo",{milliseconds:100,shots:1024,seed:42,tx_dbm:0,length_m:10000,loss_db_per_km_tenths:3,fixed_loss_db:2,sensitivity_dbm:-20,steps:100,drive:40}));
$("quantumForm").onsubmit=e=>{e.preventDefault();run(()=>propose("quantum_demo",{circuit:$("circuit").value,shots:Number($("shots").value),seed:42}))};
$("neuronForm").onsubmit=e=>{e.preventDefault();run(()=>propose("neuromorphic_demo",{steps:Number($("neuronSteps").value),drive:Number($("drive").value)}))};
$("adaptCpu").onsubmit=e=>{e.preventDefault();run(()=>propose(null,{milliseconds:Number($("adaptMs").value)},"cpu"))};
$("adaptModel").onsubmit=e=>{e.preventDefault();run(async()=>{const prompt=$("adaptivePrompt").value.trim();if(!prompt)throw Error("Enter a prompt.");await propose(null,{strategy:$("strategy").value,prompt},"model");$("adaptivePrompt").value=""})};
$("snapshot").onclick=()=>run(()=>propose("sample_telemetry",{}));
$("chat").onsubmit=e=>{e.preventDefault();run(async()=>{const prompt=$("prompt").value.trim();if(!prompt)throw Error("Enter a prompt.");await propose("model_chat",{model:$("models").value,prompt});$("prompt").value=""})};
$("modelBenchmark").onclick=()=>run(()=>propose("model_benchmark",{model:$("models").value}));
function reviewBusy(value){reviewing=value;for(const id of ["approve","reject","replan"])$(id).disabled=value}
$("replan").onclick=()=>run(async()=>{
  if(!pending||reviewing)return;const g=generation,id=pending.job.id;reviewBusy(true);
  try{const {job,parameters}=await api("jobs/"+id+"/replan",{});
    if(!active||g!==generation)return;
    pending={job,parameters};$("proposal").hidden=false;
    set("proposalData",JSON.stringify({operation:job.operation,parameters,digest:job.digest,replaces:id,expires:new Date(job.expires_at*1000).toLocaleTimeString()},null,2));
    notice("Replacement proposed. Review and authorize the new digest; no job has run.");
  }finally{reviewBusy(false);await refresh()}
});
$("approve").onclick=()=>run(async()=>{if(!pending||reviewing)return;const j=pending.job;reviewBusy(true);try{await api("jobs/"+j.id+"/approve",{digest:j.digest});selected=j.id;clearProposal();notice("Authorized and queued.");await refresh();await inspect()}finally{reviewBusy(false)}});
$("reject").onclick=()=>run(async()=>{if(!pending||reviewing)return;reviewBusy(true);try{await api("jobs/"+pending.job.id+"/cancel",{});clearProposal();notice("Proposal cancelled.");await refresh()}finally{reviewBusy(false)}});
setInterval(()=>{if(active)run(refresh)},2000);
