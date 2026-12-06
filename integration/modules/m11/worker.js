'use strict';
const {decode,verify,Recent,SharedWeights}=require('./learning.js');
function main(req){
  const p=req.problem;
  if(req.operation!=='contrast' || !Array.isArray(p.reports) || p.reports.length!==3 || !p.reports.every(Number.isSafeInteger)) throw Error('three integer contrasts required (replay)');
  if(!['recent','shared'].includes(p.policy??'recent'))throw Error('policy');
  if(!Number.isSafeInteger(p.seed??1))throw Error('seed');
  const learner=(p.policy??'recent')==='recent'?new Recent(p.seed??1):new SharedWeights(p.seed??1);
  const history=p.history??[];
  if(!Array.isArray(history)||history.length>10000)throw Error('history');
  for(let i=0;i<history.length;i++){
    const action=learner.choose(i),cert=history[i];
    if(!verify(cert,action.skip,action.force))throw Error('history certificate failed');
    learner.update(cert);
  }
  const action=learner.choose(history.length),certificate=req.checking?req.certificate:decode(action.skip,j=>p.reports[j],action.force);
  const ok=verify(certificate,action.skip,action.force) && certificate.reports.every(([j,r])=>r===p.reports[j]);
  return {verified:ok,certificate,scope:'recorded contrast replay, one faulty contrast at most; no online optimality claim'};
}
try{console.log(JSON.stringify(main(JSON.parse(require('fs').readFileSync(0,'utf8')))))}catch(e){console.log(JSON.stringify({verified:false,reason:String(e).slice(0,250)}))}
