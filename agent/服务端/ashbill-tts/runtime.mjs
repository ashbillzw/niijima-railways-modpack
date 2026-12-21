import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {createHash} from 'node:crypto';
import {catalog,family,takeNext} from './voices.mjs';
import {join,dirname,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {homeClient} from './relay.mjs';
const root = fileURLToPath(new URL('.', import.meta.url));
export const log = (event, info={}) => console.log(JSON.stringify({time:new Date().toISOString(),event,...info}));
export function fault(status, code) { return Object.assign(new Error(code), {status,code}); }

// Each child exclusively owns its model, including native GPU memory.
class Worker {
  constructor(cfg,file,mode) {
    this.mode = mode;
    const python=cfg[mode]?.python??cfg.python;
    const py = python ? resolve(dirname(file),python)
      : resolve(dirname(file),cfg.voiceRoot,'env',process.platform==='win32'?'Scripts/python.exe':'bin/python');
    const child = this.child = spawn(py,['-B','-X','utf8',join(root,'worker.py'),file,mode],
      {windowsHide:true, cwd:root, stdio:['pipe','pipe','pipe'], env:{...process.env,
       PYTHONUTF8:'1', PYTHONDONTWRITEBYTECODE:'1', TQDM_DISABLE:'1', OMP_NUM_THREADS:String(cfg.threads),
       ...(mode==='cpu'?{OPENBLAS_NUM_THREADS:'1',MKL_NUM_THREADS:'1',CUDA_VISIBLE_DEVICES:'-1'}:{})}});
    // Never log request text, binary data or tracebacks containing input.
    child.stderr.resume();
    child.on('error',()=>this.fail());
    child.stdin.on('error',()=>this.fail());
    child.stdout.on('error',()=>this.fail());
    child.on('exit',()=>this.fail());
    child.stdout.on('data',chunk=>{
      const p = this.pending;
      if (!p) return this.fail();
      p.chunks.push(chunk);
      p.bytes += chunk.length;
      if (p.bytes < 4) return;
      if (!p.length) {
        const header = p.chunks[0].length >= 4 ? p.chunks[0] : Buffer.concat(p.chunks,4);
        p.length = p.ready ? 4 : header.readUInt32LE() + 4;
        if (p.length > 9 * 1024 * 1024) return this.fail();
      }
      if(p.bytes < p.length) return;
      const buf = Buffer.concat(p.chunks);
      if (p.bytes !== p.length || (p.ready ? buf.toString() !== 'RDY1'
          : buf.length > 4 && (buf.toString('ascii',4,8)!=='RIFF' || buf.length<48))) return this.fail();
      this.pending = null;
      clearTimeout(p.timer);
      if (!p.ready && buf.length === 4) p.reject(fault(422,'unpronounceable_input'));
      else p.resolve(buf.subarray(4));
    });
  }
  fail() {
    this.dead = true;
    if (this.pending) {
      clearTimeout(this.pending.timer);
      this.pending.reject(fault(503,'engine_unavailable'));
      this.pending = null;
    }
    if (!this.child.stdin.destroyed) this.child.stdin.end();
  }
  async read(ms,text) {
    if (this.dead || this.pending) throw fault(503,'engine_unavailable');
    return new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>{
        reject(fault(504,'generation_timeout'));
        this.fail();
      },ms);
      this.pending={ready:text===undefined,chunks:[],bytes:0,timer,resolve,reject};
      if(text!==undefined) this.child.stdin.write(JSON.stringify(text)+'\n');
    });
  }
  async close() {
    this.fail();
    if(this.child.exitCode!==null || this.child.signalCode!==null || !this.child.pid) return;
    const timer=setTimeout(()=>this.child.kill(),4000);
    try { await once(this.child,'exit'); } catch {} finally {clearTimeout(timer);}
  }
}

export class Runtime {
  constructor(cfg,file) {
    this.cfg=cfg; this.file=file;
    this.cache=new Map(); this.bytes=0; this.requests=new Map();
    this.tail=Promise.resolve(); this.retryAfter=0;
    this.policy='config';
    this.retention=cfg.idleSeconds || Infinity;
    if(cfg.role==='relay'){
      if(cfg.engine!=='cpu'||cfg.prewarm||!cfg.home)throw Error('Relay requires CPU, no prewarm and a home origin');
      this.home=homeClient(cfg,file);
      this.stopHome=new AbortController();
      this.retention=0;
    } else if(cfg.role && cfg.role!=='standalone')throw Error('invalid role');
    this.voices=catalog(cfg,file);
    this.queue=[];
    this.limits={ahead:3,skips:2,waitMs:30000,...cfg.reorder};
    for(const n of Object.values(this.limits))
      if(!Number.isSafeInteger(n)||n<0)throw Error('invalid reorder limit');
  }
  status(){
    return {policy:this.policy,engine:this.worker?.dead ? null : this.worker?.mode ?? null, pending:this.requests.size,
      cached:this.cache.size, fallback:this.retryAfter>Date.now()};
  }
  async run(text,voice) {
    const cfg=this.cfg;
    const zh=voice==='shizuka-zh';
    if(this.home){
      const result=await this.home(text,this.stopHome.signal,voice);
      if(result)return result;
      if(voice!==cfg.voice)throw fault(503,'voice_unavailable');
      log('home_backup');
    }
    // The JP ONNX export takes only phoneme IDs. Never retry Mandarin without BERT.
    if(zh && this.retryAfter>Date.now())throw fault(503,'voice_unavailable');
    const engine=family(voice);
    const modes=engine!=='sovits' ? [engine] : zh ? ['graph'] :
      cfg.engine==='auto' ? (this.retryAfter>Date.now()?['cpu']:['graph','cpu']) : [cfg.engine];
    const deadline=Date.now()+cfg.timeoutSeconds*1000;
    for (const mode of modes) {
      try {
        if(this.stopping) throw fault(503,'stopping');
        if(this.worker?.dead || this.worker?.mode!==mode) {
          await this.worker?.close();
          if(this.stopping) throw fault(503,'stopping');
          const start=Date.now();
          this.worker=new Worker(cfg,this.file,mode);
          await this.worker.read(Math.max(1, Math.min(engine==='sovits'?45000:120000,deadline-Date.now())));
          log('loaded',{mode,ms:Date.now()-start});
        }
        const wav=await this.worker.read(Math.max(1,deadline-Date.now()),zh||engine!=='sovits' ? {voice,text} : text);
        return {wav,engine:mode};
      } catch(e) {
        if(e.status===422 || this.stopping) throw e;
        log('engine_failure',{mode,code:e.code});
        await this.worker?.close(); this.worker=null;
        if(mode===modes.at(-1) || Date.now()>=deadline) throw e;
        this.retryAfter=Date.now()+300000;
      }
    }
  }
  setPolicy(policy){
    if(this.home && policy!=='config')throw Error('Relay cannot use desktop policies');
    const delays={resident:Infinity,hour:3600,instant:0,config:this.cfg.idleSeconds || Infinity};
    if(!Object.hasOwn(delays,policy)) throw Error('invalid policy');
    this.policy=policy;
    this.retention=this.home?0:delays[policy];
    this.scheduleIdle();
    log('policy',{policy});
    if((policy==='resident'||(policy==='config' && this.cfg.prewarm)) &&
        (!this.worker || this.worker.dead) && !this.requests.size){
      this.speak('準備ができました。',new AbortController().signal,{warmup:true})
        .then(r=>log('warmed',{mode:r.engine})).catch(e=>log('warmup_failed',{code:e.code}));
    }
  }
  scheduleIdle(){
    clearTimeout(this.idle);
    if(this.stopping || this.requests.size || !this.worker || this.retention===Infinity) return;
    const unload=()=>{
      const old=this.worker;
      this.worker=null;
      this.tail=this.tail.then(()=>old.close()).then(()=>log('unloaded'));
    };
    if(this.retention===0) unload();
    else this.idle=setTimeout(unload,this.retention*1000).unref();
  }
  speak(text,signal,{voice=this.cfg.voice,warmup=false}={}){
    const key=createHash('sha256').update(JSON.stringify([voice,text])).digest('hex');
    const old=this.cache.get(key);
    if(old && !warmup){
      this.scheduleIdle();
      this.cache.delete(key); this.cache.set(key,old);
      return Promise.resolve({...old,hit:'hit'});
    }
    const existing=this.requests.get(key);
    if(existing){
      existing.listeners.add(signal);
      return existing.promise.then(v=>({...v,hit:'shared'}));
    }
    if(this.requests.size>=this.cfg.maxPending) throw fault(429,'queue_full');
    clearTimeout(this.idle);
    const entry={...Promise.withResolvers(),listeners:new Set([signal]),key,text,voice,warmup,queued:Date.now(),skips:0};
    this.requests.set(key,entry);
    this.queue.push(entry);
    this.tail=this.tail.then(()=>this.dispatch());
    return entry.promise;
  }
  async dispatch(){
    const now=Date.now();
    this.queue=this.queue.filter(job=>{
      const cancelled=this.stopping||[...job.listeners].every(s=>s.aborted);
      if(!cancelled&&now-job.queued<this.cfg.timeoutSeconds*1000)return true;
      this.requests.delete(job.key);
      job.reject(cancelled?fault(503,'cancelled'):fault(504,'queue_timeout'));
      return false;
    });
    if(!this.queue.length)return this.scheduleIdle();
    const mode=this.worker?.dead?null:this.worker?.mode;
    const hot=mode&&(['qwen','irodori'].includes(mode)?mode:'sovits');
    const job=takeNext(this.queue,hot,now,this.limits);
    const {key,text,voice,warmup}=job;
    try{
      const result=await this.run(text,voice);
      const limit=this.cfg.cacheMiB*1048576;
      if(!warmup && result.wav.length<=limit){
        this.cache.set(key,result); this.bytes+=result.wav.length;
        while(this.bytes>limit){
          const k=this.cache.keys().next().value;
          this.bytes-=this.cache.get(k).wav.length; this.cache.delete(k);
        }
      }
      job.resolve({...result,hit:'miss'});
    }catch(e){job.reject(e);}
    finally{this.requests.delete(key);this.scheduleIdle();}
  }
  async close(){
    this.stopping=true;clearTimeout(this.idle);
    this.stopHome?.abort();
    await this.worker?.close();
    await this.tail;
  }
}
