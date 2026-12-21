import https from 'node:https';
import {readFileSync} from 'node:fs';
import {dirname,resolve} from 'node:path';
import {setTimeout as wait} from 'node:timers/promises';

const unavailable=()=>Object.assign(Error('home_unavailable'),{status:503,code:'home_unavailable'});

// A silent *probe* is the only transport failure that may authorize local CPU.
// Once there is a reply, a timeout of the synthesis request never changes its owner.
export async function chooseHome(probe,speech){
  let state=await probe();
  if(state==='silent')state=await probe();
  if(state==='silent'||state==='disabled')return null;
  if(state!=='online')throw unavailable();
  const result=await speech();
  if(!result?.wav)throw unavailable();
  return result;
}

export function homeClient(cfg,file){
  const home=cfg.home;
  const {probeTimeoutMs=500,probeRetryMs=100}=cfg;
  if(!Number.isInteger(probeTimeoutMs)||probeTimeoutMs<1||probeTimeoutMs>60000||
     !Number.isInteger(probeRetryMs)||probeRetryMs<0||probeRetryMs>60000)
    throw Error('Invalid home probe timing');
  const url=new URL(home.origin);
  if(url.protocol!=='https:'||url.username||url.password||url.href!==url.origin+'/')throw Error('Expected home HTTPS origin');
  const load=path=>readFileSync(resolve(dirname(file),path));
  const ca=load(home.ca);
  const token=load(home.keyFile).toString('utf8').trim();
  if(token.length<32)throw Error('Invalid home project credential');
  function request(path,body,timeout,signal){
    return new Promise((ok,fail)=>{
      const probe=!body;
      let received=false;
      const req=https.request(new URL(path,url),{ca,agent:false,signal,method:probe?'GET':'POST',
        headers:{authorization:'Bearer '+token,'content-type':'application/json'}},res=>{
        received=true;
        const chunks=[];
        let size=0;
        res.on('data',chunk=>{
          size+=chunk.length;
          if(size>(probe?8192:9*1024*1024))res.destroy(unavailable());
          else chunks.push(chunk);
        });
        res.on('error',()=>fail(unavailable()));
        res.on('end',()=>{
          if(res.statusCode!==200){
            if(res.statusCode===429)fail(Object.assign(Error('queue_full'),{status:429,code:'queue_full'}));
            else fail(unavailable());
            return;
          }
          const data=Buffer.concat(chunks);
          if(probe){
            let state;
            try{state=JSON.parse(data)}catch{return fail(unavailable())}
            if(state?.service!=='ashbill-tts')return fail(unavailable());
            return ok(state.disabled===true?'disabled':'online');
          }
          if(data.length<=44||data.toString('ascii',0,4)!=='RIFF'||data.toString('ascii',8,12)!=='WAVE'||
             data.readUInt32LE(24)!==32000||data.readUInt32LE(40)!==data.length-44)return fail(unavailable());
          ok({wav:data,engine:'home'});
        });
      });
      const timer=setTimeout(()=>req.destroy(Object.assign(Error('timeout'),{code:'ETIMEDOUT'})),timeout);
      req.on('close',()=>clearTimeout(timer));
      req.on('information',()=>{received=true});
      req.on('error',e=>{
        if(probe&&!received&&!signal.aborted&&!req.socket?.bytesRead&&
           ['ETIMEDOUT','EHOSTUNREACH','ENETUNREACH','ECONNREFUSED'].includes(e.code))return ok('silent');
        fail(unavailable());
      });
      req.end(body);
    });
  }
  return async (input,signal,voice=cfg.voice)=>{
    let retry=false;
    return chooseHome(async()=>{
      if(retry)await wait(probeRetryMs,undefined,{signal});
      retry=true;
      return request('/health',null,probeTimeoutMs,signal);
    },()=>request('/v1/audio/speech',JSON.stringify({input,model:cfg.model,voice,response_format:'wav'}),
       cfg.timeoutSeconds*1000,signal));
  };
}
