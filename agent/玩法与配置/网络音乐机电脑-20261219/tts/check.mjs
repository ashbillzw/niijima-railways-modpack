import vm from 'node:vm';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const script=readFileSync('flow.js','utf8');
let raf,errors=0;
const state={
 generating:'test',sampleText:'test', sampleTitle:'test', defaultScene:'hot',URLSearchParams,location:{search:''},performance:{now:()=>0},
 messages:{queue:'N',error:'err',voice:'voice',warm:'warm',encode:'encode',burn:'burn',fallback:'fallback'},
 fields:[{addEventListener(){}},{},{}],job:null,counter:0,source:{tts:true},inv:[],ro:true,drag:null,pressed:null,hint:'',failure:'',
 draw(){},canCraft(){return !state.inv[1]&&state.inv[0]},failJob(){errors++;state.job=null},
 requestAnimationFrame(f){raf=f}
};
vm.runInNewContext(script,state);
for(const sc of ['hot','cold','queue','backup','failure']){
 const exec=expr=>vm.runInNewContext(expr,state);
 state.inv=[{n:2},null];state.fields[0].value=sc;state.fields[1].value=sc;
 exec('scenario="'+sc+'";speakDemo()');
 const stale=raf;
 exec('cancelSpeech()'); stale(20000);
 assert.equal(state.inv[0].n,2);assert(!state.inv[1]);
 exec('speakDemo()');
 const seen=new Set();
 for(let i=0;i<12000&&state.job;i+=100){seen.add(state.job.message);raf(i)}
 assert(!state.job);
 assert.equal(state.inv[0].n,sc==='failure'?2:1);
 if(sc==='failure'){assert.equal(errors,1);assert(!state.inv[1])}
 else{
  assert.equal(state.inv[1].name,sc);
  state.inv[1]=null;
  exec('speakDemo()');assert(state.job.fast);raf(999);
  assert.equal(state.inv[0],null);assert(state.inv[1]);
 }
 console.log(sc,...seen);
}
