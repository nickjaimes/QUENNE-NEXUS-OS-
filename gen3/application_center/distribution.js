const PACKAGE_RELEASE='quenne-package-release-v1',PACKAGE_LIMIT=33*1024*1024,PACKAGE_JSON_LIMIT=128*1024;
const PACKAGE_HEX=/^[0-9a-f]{64}$/;
function packageFilename(n){return typeof n==='string'&&n===n.trim()&&/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$/.test(n)&&!n.includes('..')&&!n.endsWith('.')&&!/^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$/i.test(n.split('.')[0])}
function packageIdentity(name,version,repositoryId,commit,fixture=false){
 if(typeof name!=='string'||name!==name.trim()||!/^[a-z0-9][a-z0-9-]{0,62}$/.test(name)||typeof version!=='string'||version!==version.trim()||!/^(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})(?:-[a-zA-Z0-9][a-zA-Z0-9.-]{0,31})?$/.test(version))throw Error('Invalid package slug or semantic version.');
 if(fixture){if(repositoryId!==null||commit!==null)throw Error('Fixture cannot claim a source commit.');return {name,version,repositoryId:null,commit:null,sourceBinding:'development-fixture'}}
 if(typeof repositoryId!=='string'||repositoryId!==repositoryId.trim()||!/^[1-9][0-9]{0,23}$/.test(repositoryId)||typeof commit!=='string'||commit.length!==40||!/^[0-9a-f]{40}$/.test(commit))throw Error('Full repository ID and 40-character commit required.');
 return {name,version,repositoryId,commit,sourceBinding:'operator-asserted'};
}
function validateReleaseDescriptor(value){
 if(!value||value.schema!==PACKAGE_RELEASE||Object.keys(value).sort().join(',')!==['schema','name','version','repositoryId','commit','sourceBinding','archive','size','sha256','manifestSha256'].sort().join(','))throw Error('Invalid release descriptor schema.');
 const identity=packageIdentity(value.name,value.version,value.repositoryId,value.commit,value.sourceBinding==='development-fixture');
 if(value.sourceBinding!==identity.sourceBinding||!packageFilename(value.archive)||!value.archive.endsWith('.zip')||!Number.isSafeInteger(value.size)||value.size<1||value.size>PACKAGE_LIMIT||typeof value.sha256!=='string'||value.sha256.length!==64||!PACKAGE_HEX.test(value.sha256)||typeof value.manifestSha256!=='string'||value.manifestSha256.length!==64||!PACKAGE_HEX.test(value.manifestSha256))throw Error('Invalid release metadata.');
 const clean={schema:PACKAGE_RELEASE,...identity,archive:value.archive,size:value.size,sha256:value.sha256,manifestSha256:value.manifestSha256};
 return clean;
}
// Descriptor bytes must use the exact canonical representation produced by native CLI.
function canonicalRelease(obj){const sorted={};Object.keys(obj).sort().forEach(k=>sorted[k]=obj[k]);return JSON.stringify(sorted)+'\n'}
function parseReleaseBytes(bytes){if(bytes.byteLength>PACKAGE_JSON_LIMIT)throw Error('Metadata exceeds limit.');const text=new TextDecoder('utf-8',{fatal:true}).decode(bytes);const d=validateReleaseDescriptor(JSON.parse(text));if(text!==canonicalRelease(d))throw Error('Descriptor must be canonical; duplicate keys, reformatting or extra fields rejected.');return d}
async function packageDigest(bytes,cryptoProvider=globalThis.crypto){if(!cryptoProvider?.subtle)throw Error('Web cryptography unavailable. Use the native CLI.');const hash=await cryptoProvider.subtle.digest('SHA-256',bytes);return Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('')}
async function checkArchive(archive,descriptorBytes,cryptoProvider=globalThis.crypto){
 const d=parseReleaseBytes(descriptorBytes);
 if(archive.byteLength!==d.size||archive.byteLength>PACKAGE_LIMIT||await packageDigest(archive,cryptoProvider)!==d.sha256)throw Error('Archive size or SHA-256 mismatch.');
 return d;
}
async function checkPublisher(descriptorBytes,signature,publicDer,pin,cryptoProvider=globalThis.crypto){
 parseReleaseBytes(descriptorBytes);const bytes=new Uint8Array(publicDer),prefix=[48,42,48,5,6,3,43,101,112,3,33,0];
 if(!PACKAGE_HEX.test(pin)||signature.byteLength!==64||bytes.length!==44||prefix.some((b,i)=>bytes[i]!==b))throw Error('Valid Ed25519 DER key, signature and independent lowercase SHA-256 fingerprint required.');
 if(await packageDigest(publicDer,cryptoProvider)!==pin)throw Error('Key fingerprint mismatch.');
 const key=await cryptoProvider.subtle.importKey('spki',publicDer,{name:'Ed25519'},false,['verify']);
 if(!await cryptoProvider.subtle.verify({name:'Ed25519'},key,signature,descriptorBytes))throw Error('Signature does not match.');
 return 'signature-valid-for-pinned-key';
}
function buildPackagePlan(name,version,repositoryId,commit,artifact){
 const ident=packageIdentity(name,version,repositoryId,commit);
 if(!packageFilename(artifact))throw Error('Enter one explicit, safe artifact basename. No paths or shell syntax.');
 const zip=name+'-'+version+'.zip';if(!packageFilename(zip))throw Error('Generated filename too long.');
 return {schema:'quenne-package-plan-v1',...ident,artifact,mode:'local-manual',executed:false,build:['quenne-package','build','--name',name,'--version',version,'--repo-id',repositoryId,'--commit',commit,'--output',zip,'--',artifact],verify:['quenne-package','verify',zip,name+'-'+version+'.release.json']};
}
if(typeof module!=='undefined')module.exports={validateReleaseDescriptor,canonicalRelease,parseReleaseBytes,packageDigest,checkArchive,checkPublisher,buildPackagePlan};
