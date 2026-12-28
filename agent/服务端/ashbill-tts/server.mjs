import http from 'node:http';
import https from 'node:https';
import {isIPv4} from 'node:net';
import {randomBytes,timingSafeEqual} from 'node:crypto';
import {readFileSync,writeFileSync,mkdirSync,existsSync,unlinkSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {dirname,join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {Runtime,log,fault} from './runtime.mjs';

const root=dirname(fileURLToPath(import.meta.url));
const file=resolve(process.argv[2] ?? join(root,'config.local.json'));
const cfg=JSON.parse(readFileSync(file,'utf8').replace(/^\uFEFF/,''));
if(cfg.host!=='127.0.0.1' || !['auto','graph','native','cpu','hybrid'].includes(cfg.engine))
  throw Error('expected loopback and a supported engine');
for(const [key,lo,hi] of [['port',1,65535],['threads',1,32],['maxChars',1,4096],['cacheMiB',0,512],
                        ['maxPending',1,64],['timeoutSeconds',5,600],['idleSeconds',0,86400]]) {
  if(!Number.isInteger(cfg[key]) || cfg[key]<lo || cfg[key]>hi) throw Error('invalid '+key);
}
if(!cfg.voice || cfg.voice==='shizuka-zh' || !cfg.model || !cfg.voiceRoot || !cfg.readings ||
   Object.entries(cfg.readings).some(([k,v])=>!k || typeof v!=='string' || !v || v.length>100))
  throw Error('invalid voice configuration');
const state=cfg.stateDir ? resolve(dirname(file),cfg.stateDir) : join(dirname(file),'var');
mkdirSync(state,{recursive:true});
const policyFile=join(state,'mode');
const readPolicy=()=>existsSync(policyFile)?readFileSync(policyFile,'utf8').trim():'config';
const initialPolicy=readPolicy();
if(initialPolicy==='off') process.exit(0);
const keyfile=join(state,'api.key');
try { writeFileSync(keyfile,randomBytes(32).toString('hex'),{flag:'wx',mode:0o600}); }
catch(e){if(e.code!=='EEXIST') throw e;}
const token=readFileSync(keyfile,'utf8').trim();
if(token.length<32) throw Error('invalid local key');
const keys=[token];
const projects=join(state,'projects.json');
if(existsSync(projects)){
  const extras=JSON.parse(readFileSync(projects,'utf8').replace(/^\uFEFF/,''));
  for(const key of Object.values(extras)){
    if(typeof key!=='string'||key.length<32) throw Error('invalid project key');
    keys.push(key);
  }
}
const auth=keys.map(k=>Buffer.from('Bearer '+k));
let lanAuth;
const runtime=new Runtime(cfg,file);
const formats={mp3:['audio/mpeg','-c:a','libmp3lame','-b:a','128k','-f','mp3'],
  wav:['audio/wav','-c:a','pcm_s16le','-f','s16le'],
  pcm:['audio/pcm','-ar','24000','-c:a','pcm_s16le','-f','s16le'],
  opus:['audio/ogg','-c:a','libopus','-b:a','64k','-f','ogg'],
  aac:['audio/aac','-c:a','aac','-b:a','96k','-f','adts'],
  flac:['audio/flac','-c:a','flac','-f','flac']};
function convert(wav,format,speed,signal){
  if(format==='wav' && speed===1) return wav;
  const filters=[];
  while(speed>2){ filters.push('atempo=2'); speed/=2; }
  while(speed<.5){ filters.push('atempo=0.5'); speed*=2; }
  if(speed!==1) filters.push('atempo='+speed);
  return new Promise((resolve,reject)=>{
    const p=spawn(cfg.ffmpeg??'ffmpeg',['-v','error','-nostdin','-f','wav','-i','pipe:0','-threads','1',
      ...(filters.length?['-af',filters.join(',')]:[]), ...formats[format].slice(1),'pipe:1'],
      {windowsHide:true,stdio:['pipe','pipe','ignore'],timeout:20000,signal});
    const chunks=[];
    p.stdout.on('data',c=>chunks.push(c));
    p.stdin.on('error',()=>{});
    p.on('error',()=>reject(fault(503,'encoder_unavailable')));
    p.on('close',code=>{
      if(code!==0 || !chunks.length) return reject(fault(503,'encoding_failed'));
      if(format==='wav'){
        const header=Buffer.from(wav.subarray(0,44));
        const bytes=chunks.reduce((n,b)=>n+b.length,0);
        header.writeUInt32LE(bytes+36,4);
        header.writeUInt32LE(bytes,40);
        chunks.unshift(header);
      }
      resolve(Buffer.concat(chunks));
    });
    p.stdin.end(wav);
  });
}
async function body(req){
  if(req.headers['content-type']?.split(';')[0].trim().toLowerCase()!=='application/json') throw fault(415,'expected_json');
  const chunks=[];
  let bytes=0;
  for await(const c of req){
    bytes+=c.length;
    if(bytes>16384) throw fault(413,'payload_too_large');
    chunks.push(c);
  }
  try {
    const data=JSON.parse(new TextDecoder('utf8',{fatal:true}).decode(Buffer.concat(chunks)));
    if(!data || typeof data!=='object' || Array.isArray(data)) throw Error();
    return data;
  }catch{throw fault(400,'invalid_json');}
}
let active=0;
async function forward(path,data,signal,res){
  const reply=await runtime.home(path,data,AbortSignal.any([signal,runtime.stopHome.signal]));
  if(!reply)return false;
  const headers={'Content-Type':reply.type,'Content-Length':reply.data.length};
  if(data){
    headers['X-TTS-Engine']='home';
    if(['hit','miss','shared'].includes(reply.cache))headers['X-TTS-Cache']=reply.cache;
    log('speech',{status:reply.status,engine:'home',cache:headers['X-TTS-Cache']});
  }
  res.writeHead(reply.status,headers);
  res.end(reply.data);
  return true;
}
const limits={requestTimeout:15000,headersTimeout:10000};
async function handle(req,res){
  const started=Date.now(), controller=new AbortController();
  res.on('close',()=>controller.abort());
  res.setHeader('Cache-Control','no-store');
  const json=(obj,status=200)=>{
    res.writeHead(status,{'Content-Type':'application/json; charset=utf-8'});
    res.end(JSON.stringify(obj));
  };
  try{
    const health=req.method==='GET' && req.url==='/health';
    if(health&&!req.socket.encrypted) return json({ok:true,service:'ashbill-tts',pid:process.pid,...runtime.status(),active});
    const key=Buffer.from(req.headers.authorization??'');
    const accepted=req.socket.encrypted ? lanAuth : auth;
    if(!accepted.some(k=>key.length===k.length && timingSafeEqual(key,k))) throw fault(401,'unauthorized');
    if(health)return json({service:'ashbill-tts',disabled:cfg.lan.disabled===true,...runtime.status()});
    if(req.socket.encrypted&&cfg.lan.disabled===true)throw fault(503,'home_disabled');
    if(runtime.home&&req.method==='GET'&&['/v1/models','/v1/voices'].includes(req.url)){
      if(active>=cfg.maxPending*2)throw fault(429,'queue_full');
      active++;
      try{if(await forward(req.url,null,controller.signal,res))return}
      finally{active--;}
    }
    if(req.method==='GET' && req.url==='/v1/models')
      return json({object:'list',data:[...new Set(runtime.voices.map(v=>v.model))].map(id=>({id,object:'model',created:0,owned_by:'local'}))});
    if(req.method==='GET' && req.url==='/v1/voices')
      return json({voices:runtime.voices});
    if(req.method!=='POST' || req.url!=='/v1/audio/speech') throw fault(404,'not_found');
    if(active>=cfg.maxPending*2) throw fault(429,'queue_full');
    active++;
    try{
      const data=await body(req);
      const {input,voice,model,response_format:format='mp3',speed=1}=data;
      if(Object.keys(data).some(k=>!['input','voice','model','response_format','speed'].includes(k))) throw fault(400,'unsupported_parameter');
      // Route before local voice validation and cache lookup, including Japanese.
      if(runtime.home){
        if(await forward(req.url,data,controller.signal,res))return;
        if(voice!==cfg.voice)throw fault(503,'voice_unavailable');
        log('home_backup');
      }
      const selected=runtime.voices.find(v=>v.id===voice);
      if(!selected){
        if(voice==='shizuka-zh') throw fault(503,'voice_unavailable');
        throw fault(400,'invalid_voice');
      }
      if(model!==selected.model && model!=='tts-1') throw fault(400,'invalid_model');
      if(typeof format!=='string' || !Object.hasOwn(formats,format)) throw fault(400,'invalid_format');
      if(typeof speed!=='number'||!(speed>=.25 && speed<=4)) throw fault(400,'invalid_speed');
      if(typeof input!=='string'||!/[\p{L}\p{N}]/u.test(input)||/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(input)) throw fault(400,'invalid_input');
      if([...input].length>cfg.maxChars) throw fault(413,'input_too_long');
      const result=await runtime.speak(input.trim(),controller.signal,{voice});
      if(res.destroyed) return;
      const out=await convert(result.wav,format,speed,controller.signal);
      res.writeHead(200,{'Content-Type':formats[format][0],'Content-Length':out.length,
        'X-TTS-Engine':result.engine,'X-TTS-Cache':result.hit});
      res.end(out);
      log('speech',{ms:Date.now()-started,engine:result.engine,cache:result.hit,format,chars:input.length});
    }finally{active--;}
  }catch(e){
    const status=e.status??500, code=e.status?e.code:'internal_error';
    log('error',{status,code});
    if(!res.destroyed && !res.headersSent) json({error:{message:code,code,type:status<500?'invalid_request_error':'server_error'}},status);
  }
}
const server=http.createServer(limits,handle);
let lan;
if(cfg.lan){
  const {host,port,peer,cert,key,keyFile}=cfg.lan;
  if(cfg.role==='relay'||!isIPv4(host)||host==='0.0.0.0'||!isIPv4(peer)||!Number.isInteger(port)||port<1||port>65535)
    throw Error('Invalid LAN listener');
  const read=path=>readFileSync(resolve(dirname(file),path));
  const projectKey=read(keyFile).toString('utf8').trim();
  if(projectKey.length<32)throw Error('Invalid LAN project credential');
  lanAuth=[Buffer.from('Bearer '+projectKey)];
  lan=https.createServer({...limits,cert:read(cert),key:read(key)},(req,res)=>{
    if(req.socket.remoteAddress!==peer){res.destroy();return;}
    handle(req,res);
  });
  lan.maxConnections=12;
  lan.prependListener('connection',socket=>{
    if(socket.remoteAddress!==peer)socket.destroy();
  });
  lan.on('listening',()=>log('lan_listening',{port}));
  lan.on('error',e=>{
    log('lan_error',{code:e.code});
    // The LAN adapter may still be starting when the user logs in.
    if(e.code==='EADDRNOTAVAIL'&&!closing)
      setTimeout(()=>{if(!closing)lan.listen(port,host)},10000).unref();
  });
}
server.maxConnections=48;
server.listen(cfg.port,cfg.host,()=>{
  if(lan)lan.listen(cfg.lan.port,cfg.lan.host);
  log('listening',{port:cfg.port});
  if(!process.send){
    const stopFile=join(state,'stop-'+process.pid);
    const reloadFile=join(state,'mode-'+process.pid);
    if(existsSync(stopFile)) unlinkSync(stopFile);
    const timer=setInterval(()=>{
      if(existsSync(reloadFile)){
        unlinkSync(reloadFile);
        try {runtime.setPolicy(readPolicy());}
        catch {log('policy_failed');}
      }
      if(!existsSync(stopFile)) return;
      clearInterval(timer);
      unlinkSync(stopFile);
      shutdown();
    },500);
    timer.unref();
  }
  runtime.setPolicy(initialPolicy);
});
let closing=false;
async function shutdown(){
  if(closing) return;
  closing=true;
  lan?.close();
  server.close();
  await runtime.close();
  log('stopped');
}
for(const sig of ['SIGINT','SIGTERM','SIGBREAK']) process.on(sig,shutdown);
if(process.send) {
  process.on('message',msg=>{if(msg==='stop'){process.disconnect();shutdown();}});
  process.on('disconnect',shutdown);
}
