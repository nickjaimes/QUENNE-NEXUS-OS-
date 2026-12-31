const EVIDENCE_SCHEMA='quenne-native-evidence-v1',EVIDENCE_COLLECTION='quenne-evidence-collection-v1';
const VERIFICATION_PROFILES={
 'Python':'Review dependency lock/pins; use a reviewed isolated Python environment and the project’s own tests.',
 'Node.js':'Review package scripts and lockfile before any install; verify build and tests in an isolated environment.',
 'Rust':'Review Cargo manifests and build scripts; then run reviewed isolated build and tests.',
 'Go':'Review modules and dependency sources; then run reviewed build and tests.',
 'JVM':'Review build plugins and dependencies; then run reviewed build and tests.',
 'Container':'Review the image recipe, digest and provenance; use a local, explicitly approved rootless smoke run.',
 'Static web':'Inspect HTML and scripts; run browser interaction and responsive regression tests.',
 'Debian packaging':'Review package metadata and maintainer scripts; use a disposable Debian test environment.',
 'Native build':'Review build configuration, toolchain and target architecture; compile and test in an isolated environment.'
};
function recommendVerification(evidence){
 if(!Array.isArray(evidence))throw Error('Expected runtime evidence array.');
 const known=[...new Set(evidence.map(x=>x?.runtime).filter(x=>Object.hasOwn(VERIFICATION_PROFILES,x)))];
 return known.length?known.map(runtime=>({runtime,steps:VERIFICATION_PROFILES[runtime]})):[{runtime:'Unknown',steps:'Inspect the pinned source and identify a safe test target before executing anything.'}];
}
function evidenceImageValid(x){return typeof x==='string'&&x.length<=300&&/^[a-z0-9][a-z0-9.:-]*\/[a-z0-9][a-z0-9._/-]*@sha256:[0-9a-f]{64}$/.test(x)&&!x.includes('..')&&!x.includes('//')&&(/[.:]/.test(x.split('/')[0])||x.split('/')[0]==='localhost')}
function validateNativeEvidence(r){
 const basic=r&&r.schema===EVIDENCE_SCHEMA&&typeof r.reportId==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(r.reportId)&&typeof r.createdAt==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(r.createdAt)&&Number.isFinite(Date.parse(r.createdAt))&&new Date(r.createdAt).toISOString()===r.createdAt&&Number.isSafeInteger(r.durationMs)&&r.durationMs>=0&&typeof r.hostSystem==='string'&&/^[A-Za-z0-9_.-]{1,40}$/.test(r.hostSystem)&&typeof r.architecture==='string'&&/^[A-Za-z0-9_.-]{1,40}$/.test(r.architecture)&&(r.exitCode===null||Number.isInteger(r.exitCode)&&r.exitCode>=-255&&r.exitCode<=255);
 if(!basic)throw Error('Invalid evidence metadata.');
 const out={schema:EVIDENCE_SCHEMA,reportId:r.reportId,createdAt:r.createdAt,kind:r.kind,hostSystem:r.hostSystem,architecture:r.architecture,durationMs:r.durationMs,outcome:r.outcome,exitCode:r.exitCode};
 if(r.kind==='builtin-probe'){
  if(r.probe!=='quenne-fixed-v1'||!((r.outcome==='probe-pass'&&r.exitCode===0)||(r.outcome==='probe-fail'&&r.exitCode!==null)||(r.outcome==='blocked-or-error'&&r.exitCode===null)))throw Error('Invalid probe outcome.');
  return {...out,probe:r.probe};
 }
 if(r.kind!=='container-smoke'||typeof r.repositoryId!=='string'||!/^[1-9][0-9]{0,23}$/.test(r.repositoryId)||typeof r.commit!=='string'||!/^[0-9a-f]{40}$/.test(r.commit)||!evidenceImageValid(r.image)||r.imageBinding!=='operator-asserted')throw Error('Invalid container evidence identity.');
 const reserved=[125,126,127];
 if(!((r.outcome==='exit-zero'&&r.exitCode===0)||(r.outcome==='engine-or-command-error'&&reserved.includes(r.exitCode))||(r.outcome==='exit-nonzero'&&r.exitCode!==null&&r.exitCode!==0&&!reserved.includes(r.exitCode))||(r.outcome==='blocked-or-error'&&r.exitCode===null)))throw Error('Exit outcome does not match the recorded code.');
 return {...out,repositoryId:r.repositoryId,commit:r.commit,image:r.image,imageBinding:'operator-asserted'};
}
function mergeEvidence(existing,incoming){
 if(!Array.isArray(existing)||!Array.isArray(incoming)||existing.length>250||incoming.length>250)throw Error('Evidence collection limit: 250 reports.');
 const map=new Map();
 for(const raw of [...existing,...incoming]){const r=validateNativeEvidence(raw),old=map.get(r.reportId);if(old&&JSON.stringify(old)!==JSON.stringify(r))throw Error('Conflicting evidence with the same report ID. Import rejected.');map.set(r.reportId,r)}
 if(map.size>250)throw Error('Evidence collection limit: 250 reports.');
 return [...map.values()].sort((a,b)=>b.createdAt.localeCompare(a.createdAt));
}
function testPlanIdentity(repositoryId,commit,image){
 if(typeof repositoryId!=='string'||!/^[1-9][0-9]{0,23}$/.test(repositoryId)||typeof commit!=='string'||!/^[0-9a-f]{40}$/.test(commit)||!evidenceImageValid(image))throw Error('Select a repository and enter a full commit SHA and digest-pinned image.');
 const args=['--repo-id',repositoryId,'--commit',commit,'--image',image];
 return {schema:'quenne-native-test-plan-v1',repositoryId,commit,image,imageBinding:'operator-asserted',mode:'plan-only',executed:false,preview:['quenne-verify','plan',...args],run:['quenne-verify','container',...args,'--output','quenne-native-report.json']};
}
if(typeof module!=='undefined')module.exports={recommendVerification,validateNativeEvidence,mergeEvidence,testPlanIdentity};
