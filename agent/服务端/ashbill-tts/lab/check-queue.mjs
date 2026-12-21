import assert from 'node:assert/strict';
import {Runtime} from '../runtime.mjs';
import {catalog,takeNext} from '../voices.mjs';

const voices=catalog({role:'relay',home:{qwen:true,irodori:true,mandarin:true},voice:'shizuka',model:'gpt-sovits'});
assert.deepEqual([...new Set(voices.map(v=>v.name))],[
  '千问-苏瑶','Irodori-奶龙','SoVITS-乌冬','Irodori-火龙','Irodori-猪排','Irodori-骷髅','千问-十三','千问-小野杏','千问-晓东']);
assert.equal(new Set(voices.map(v=>v.id)).size,26);
const r=new Runtime({voice:'shizuka',maxPending:8,timeoutSeconds:90,cacheMiB:1});
const q='qwen-serena-zh',v='qwen-vivian-ru',s='shizuka',i='irodori-nailong-ja',h='irodori-huolong-ja';
const jobs=(...voices)=>voices.map(voice=>({voice,queued:0,skips:0}));
const next=(queue,now=0)=>takeNext(queue,'qwen',now,r.limits).voice;
assert.equal(next(jobs(s,i,h,q)),q);
assert.equal(next(jobs(s,i,h,s,q)),s);
assert.equal(next(jobs(s,q),30000),s);
const barrier=jobs(i,s,q);
barrier[1].skips=2;
assert.equal(next(barrier),i);
const queue=jobs(s,q,v,q);
assert.deepEqual([next(queue),next(queue),next(queue)],[q,v,s]);

const started=Promise.withResolvers(),resume=Promise.withResolvers(),order=[];
r.run=async(text,voice)=>{
  order.push(voice);
  if(order.length===1){started.resolve();await resume.promise;}
  const mode=voice===s?'graph':voice.split('-')[0];
  r.worker={mode,close:async()=>{}};
  return {wav:Buffer.from(text),engine:mode};
};
const send=(voice,text=voice,c=new AbortController())=>r.speak(text,c.signal,{voice});
const first=send(q);
await started.promise;
const c=new AbortController();
const cancelled=assert.rejects(send(q,'cancelled',c),{code:'cancelled'});
c.abort();
const results=Promise.all([first,send(s),send(i),send(h),send(v),send(v),cancelled]);
resume.resolve();
assert.equal((await results)[5].hit,'shared');
assert.deepEqual(order,[q,v,s,i,h]);
assert.equal((await send(s)).hit,'hit');
assert.equal(r.requests.size,0);
r.home=async()=>null;
r.stopHome=new AbortController();
await assert.rejects(Runtime.prototype.run.call(r,'text',i),{code:'voice_unavailable'});
await r.close();
console.log('catalog, reorder bounds, sharing, cancellation, cache and CPU voice guard OK');
