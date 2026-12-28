export const CHECKS=['ISO generated from the build recipe','SHA-256 checksum verified','BIOS live boot marker observed','UEFI live boot marker observed','XFCE desktop and QUENNE launcher verified'];
export function plan(target,ram,firmware,checks=[]){
 if(!['intel-mac','pc','apple-silicon'].includes(target)||!['bios','uefi'].includes(firmware)||!Number.isInteger(ram)||ram<1||ram>64||!Array.isArray(checks)||checks.some(x=>!Number.isInteger(x)||x<0||x>=CHECKS.length))throw Error('Invalid test plan');
 return {version:'0.3.0-beta.6.1',target,architecture:'amd64',firmware,guest_ram_gib:ram,guest_disk:'none (live ISO optical media)',network:'disabled for smoke test',recommended_ram_met:ram>=4,mode:target==='apple-silicon'?'x86-64 emulation required':'x86-64 virtualization on compatible hardware',manual_evidence:[...new Set(checks)].sort().map(x=>CHECKS[x]),verification:'self-reported checklist, not automated hardware detection'};
}
