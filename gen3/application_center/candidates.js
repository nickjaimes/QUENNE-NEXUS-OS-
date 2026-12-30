const CANDIDATE_SCHEMA='quenne-candidate-review-v1';
const CANDIDATE_DECISIONS=['Unreviewed','Application candidate','Research/support','Needs review','Excluded'];
function validateCandidateReviews(value){
 if(!value||value.schema!==CANDIDATE_SCHEMA||!Array.isArray(value.records)||value.records.length>10000)throw Error('Invalid candidate-review records.');
 const seen=new Set();return {schema:CANDIDATE_SCHEMA,records:value.records.map(r=>{
  if(!r||typeof r.repositoryId!=='string'||!/^[1-9][0-9]{0,23}$/.test(r.repositoryId)||seen.has(r.repositoryId)||!CANDIDATE_DECISIONS.slice(1).includes(r.decision))throw Error('Invalid or duplicate candidate decision.');
  seen.add(r.repositoryId);return {repositoryId:r.repositoryId,decision:r.decision};
 })};
}
function candidateRows(repos,official,review){
 const map=new Map(),decisions=new Map(validateCandidateReviews(review).records.map(r=>[r.repositoryId,r.decision]));
 for(const row of official.records){if(row.repositoryId){if(!map.has(row.repositoryId))map.set(row.repositoryId,[]);map.get(row.repositoryId).push(row.number)}}
 return repos.map(r=>({repositoryId:r.id,name:r.name,sourceStatus:r.status,decision:decisions.get(r.id)??'Unreviewed',officialNumbers:map.get(r.id)??[],nativeVerified:false}));
}
function candidateSummary(rows){return {publicRepositories:rows.length,sourceAvailable:rows.filter(r=>r.sourceStatus==='Source available').length,reviewed:rows.filter(r=>r.decision!=='Unreviewed').length,applicationCandidates:rows.filter(r=>r.decision==='Application candidate').length,officialMappedRepositories:rows.filter(r=>r.officialNumbers.length).length,nativeVerified:0}}
if(typeof module!=='undefined')module.exports={validateCandidateReviews,candidateRows,candidateSummary,CANDIDATE_SCHEMA,CANDIDATE_DECISIONS};
