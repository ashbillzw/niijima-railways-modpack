import {fork,execFileSync} from 'node:child_process';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
import {once} from 'node:events';
import {setTimeout as wait} from 'node:timers/promises';
import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('..',import.meta.url));
const cfg=JSON.parse(readFileSync(join(root,'config.local.json'),'utf8').replace(/^\uFEFF/,''));
delete cfg.lan;
const dir=join(root,'var','smoke');
mkdirSync(dir,{recursive:true});
const input='まもなく、新島駅に到着します。お出口は左側です。';
async function check(noGPU){
  const opts={...cfg,engine:'auto',prewarm:false,port:noGPU?18794:18793,maxPending:2,idleSeconds:3};
  const config=join(dir,'check.json');
  writeFileSync(config,JSON.stringify(opts));
  const child=fork(join(root,'server.mjs'),[config],{windowsHide:true,env:noGPU?{...process.env,CUDA_VISIBLE_DEVICES:'-1'}:process.env});
  const base='http://127.0.0.1:'+opts.port;
  try{
    let ready=false;
    for(let i=0;i<50;i++){
      if(child.exitCode!==null) throw Error('service exited');
      try{ if((await fetch(base+'/health')).ok){ready=true;break;} }catch{}
      await wait(100);
    }
    assert(ready);
    const headers={Authorization:'Bearer '+readFileSync(join(dir,'var','api.key'),'utf8').trim(),'Content-Type':'application/json'};
    async function speak(args={},status=200){
      const res=await fetch(base+'/v1/audio/speech',{method:'POST',headers,
        body:JSON.stringify({model:cfg.model,voice:cfg.voice,input,response_format:'wav',...args}), signal:AbortSignal.timeout(60000)});
      const data=Buffer.from(await res.arrayBuffer());
      assert.equal(res.status,status,data.toString('utf8',0,80));
      return {data,engine:res.headers.get('x-tts-engine'),hit:res.headers.get('x-tts-cache')};
    }
    const zh={voice:'shizuka-zh',input:'東京。'};
    if(noGPU){
      const c=await speak();assert.equal(c.engine,'cpu');assert.equal(c.data.toString('ascii',0,4),'RIFF');
      await speak(zh,503);
      assert((await (await fetch(base+'/health')).json()).fallback);
      console.log('CPU failover OK');return;
    }
    assert.equal((await fetch(base+'/v1/models')).status,401);
    for(const endpoint of ['/v1/models','/v1/voices']) assert.equal((await fetch(base+endpoint,{headers})).status,200);
    await speak({input:' '},400);await speak({input:'あ'.repeat(401)},413);
    await speak({voice:'unknown'},400);await speak({speed:0},400);
    await speak({response_format:'invalid'},400);await speak({input:'あ'.repeat(6000)},413);
    const first=speak();
    await wait(120);
    const same=speak();
    const next=speak({input:'次は、東京です。'});
    await wait(130);
    await speak({input:'今日もお疲れ様です。'},429);
    const [a,b,c]=await Promise.all([first,same,next]);
    assert.equal(a.engine,'graph');assert.equal(a.hit,'miss');assert.equal(b.hit,'shared');
    assert.deepEqual(a.data,b.data);assert.notDeepEqual(a.data,c.data);
    assert.equal((await speak()).hit,'hit');
    const {voices}=await (await fetch(base+'/v1/voices',{headers})).json();
    assert.equal(voices.some(v=>v.id===zh.voice && v.language==='zh'),!!cfg.zhRoot);
    if(cfg.zhRoot){
      const [jp,cn]=await Promise.all([speak({input:zh.input}),speak(zh)]);
      assert.equal(jp.hit,'miss');assert.equal(cn.hit,'miss');
      assert.equal(cn.engine,'graph');assert.notDeepEqual(cn.data,jp.data);
      assert.deepEqual((await speak(zh)).data,cn.data);
      await speak({...zh,input:'A站'},422);
      await speak({...zh,input:'站'.repeat(401)},413);
    }else await speak(zh,503);
    for(const fmt of ['wav','pcm','mp3','opus','flac','aac']){
      const {data}=await speak({response_format:fmt,speed:1.25});
      assert(data.length>1000);
      if(fmt==='pcm'){assert(Math.abs(data.length/48000-3.78/1.25)<.15);continue;}
      const path=join(dir,'clip.'+fmt);
      writeFileSync(path,data);
      execFileSync('ffmpeg',['-v','error','-i',path,'-f','null','-'],{windowsHide:true});
    }
    await wait(4300);
    const state=await (await fetch(base+'/health')).json();
    assert.equal(state.engine,null);assert.equal(state.pending,0);
    console.log('HTTP, queue, cache, formats, idle OK');
  } finally {
    if(child.connected){const exited=once(child,'exit');child.send('stop');await exited;}
  }
}
if(!process.argv.includes('--failover-only')) await check(false);
if(!process.argv.includes('--graph-only')) await check(true);
