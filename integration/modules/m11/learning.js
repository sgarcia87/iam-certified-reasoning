'use strict';
// Online scheduling: the learner can call only the certified decoder and receive feedback.
const N=3;
function argmax(a) { return a.indexOf(Math.max(...a)); }
function rng(seed) { let r=seed|0; if(!r)r=1;return function(){r^=r<<13;r^=r>>>17;r^=r<<5;return r>>>0;}; }

// Read two contrasts, read the third if needed. No access to latent truth.
// A certificate binds the reports, their agreement, and the declared one-fault model.
function decode(skip, read, force=false) {
  if(!Number.isInteger(skip)||skip<0||skip>=N) throw Error('skip');
  const first=[0,1,2].filter(j=>j!==skip);
  const reports=first.map(j=>[j,read(j)]);
  if(!force && reports[0][1]===reports[1][1])
    return {status:'determined',value:reports[0][1],reports,first,bad:null,reads:4,forced:false};
  reports.push([skip,read(skip)]);
  const vals=reports.map(x=>x[1]);
  const answer=vals.find(v=>vals.filter(w=>v===w).length>=2);
  if(answer===undefined) return {status:'inconsistent',reports,first,reads:6,forced:force};
  return {status:'determined',value:answer,reports,first,bad:reports.find(x=>x[1]!==answer)?.[0]??null,reads:6,forced:force};
}
function verify(cert, skip, force=false) {
  if(!Number.isInteger(skip)||skip<0||skip>=3)return false;
  if(!cert||!Array.isArray(cert.reports)||!Array.isArray(cert.first))return false;
  const expected=[0,1,2].filter(j=>j!==skip), ids=cert.reports.map(x=>x[0]);
  if(JSON.stringify(cert.first)!==JSON.stringify(expected))return false;
  if(cert.reports.some(x=>x.length!==2||!Number.isSafeInteger(x[1])))return false;
  if(cert.reports.length!==2&&cert.reports.length!==3)return false;
  if(ids[0]!==expected[0]||ids[1]!==expected[1]|| (ids.length===3&&ids[2]!==skip))return false;
  if(cert.reads!==2*ids.length)return false;
  const a=cert.reports[0][1], b=cert.reports[1][1];
  if(ids.length===2)return !force&&cert.forced===false&&a===b&&cert.status==='determined'&&cert.value===a&&cert.bad===null;
  if(cert.forced!==force||(!force&&a===b))return false;
  const c=cert.reports[2][1];
  if(a!==b&&a!==c&&b!==c)return cert.status==='inconsistent'&&cert.value===undefined&&cert.bad===undefined;
  const value=a===b||a===c?a:b;
  const bad=a!==value?ids[0]:b!==value?ids[1]:c!==value?ids[2]:null;
  return cert.status==='determined'&&cert.value===value&&cert.bad===bad;
}
class Dot {
  constructor(){this.hist=[];}
  choose(t){let votes=[0,0,0];for(const j of this.hist)if(j>=0)votes[j]++;
    return {skip:argmax(votes),force:t%20===0};}
  update(result){if(result.forced&&result.status==='determined'){this.hist.push(result.bad??-1);if(this.hist.length>14)this.hist.shift();}}
}
class Recent {
  constructor(seed){this.count=[0,0,0];this.errors=[0,0,0];this.offset=seed%3;this.decay=Math.pow(2,-1/100);}
  choose(t){const skip=t%32===0?(this.offset+t/32)%3:argmax(this.errors.map((e,j)=>(e+1/6)/(this.count[j]+1)));
    return {skip,force:false};}
  update(result){for(let j=0;j<N;j++){this.count[j]*=this.decay;this.errors[j]*=this.decay;}
    if(result.status!=='determined')return;
    for(const j of result.first){this.count[j]++;this.errors[j]+=+(result.bad===j);}}
}
class SharedWeights {
  constructor(seed){this.w=[1/3,1/3,1/3];this.eta=1/8;this.gamma=1/32;this.alpha=1/1024;this.random=rng((seed*2654435761)^0x5f3759df);}
  choose(){this.p=this.w.map(q=>(1-this.gamma)*q+this.gamma/3);const u=this.random()/2**32;let j=u<this.p[0]?0:u<this.p[0]+this.p[1]?1:2;return {skip:j,force:false};}
  update(result){if(result.status!=='determined')return;
    // Fault is known only if one of the first two is wrong. On agreement no error is inferred for the unmeasured one.
    const b=result.bad;
    if(b!==null&&result.first.includes(b)){
      const est=1/(1-this.p[b]);
      for(let j=0;j<N;j++)if(j!==b)this.w[j]*=Math.exp(-this.eta*est);
    }
    const z=this.w.reduce((a,b)=>a+b,0);
    this.w=this.w.map(w=>(1-this.alpha)*w/z+this.alpha/3);
  }
}
module.exports={decode,verify,Dot,Recent,SharedWeights,rng,argmax};
