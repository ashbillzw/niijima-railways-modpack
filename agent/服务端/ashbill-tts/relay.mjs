import https from 'node:https';
import {readFileSync} from 'node:fs';
import {dirname,resolve} from 'node:path';
import {setTimeout as wait} from 'node:timers/promises';

const unavailable=()=>Object.assign(Error('home_unavailable'),{status:503,code:'home_unavailable'});

// A silent *probe* is the only transport failure that may authorize local CPU.
// Once there is a reply, a timeout of the synthesis request never changes its owner.
export async function chooseHome(probe,forward){
  let state=await probe();
  if(state==='silent')state=await probe();
  if(state==='silent'||state==='disabled')return null;
  if(state!=='online')throw unavailable();
  return forward();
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
      const probe=path==='/health';
      const limit=probe?8192:body?32*1024*1024:256*1024;
      let received=false;
      const req=https.request(new URL(path,url),{ca,agent:false,signal,method:body?'POST':'GET',
        headers:{authorization:'Bearer '+token,'content-type':'application/json'}},res=>{
        received=true;
        const chunks=[];
        let size=0;
        res.on('data',chunk=>{
          size+=chunk.length;
          if(size>limit)res.destroy(unavailable());
          else chunks.push(chunk);
        });
        res.on('error',()=>fail(unavailable()));
        res.on('end',()=>{
          const data=Buffer.concat(chunks);
          if(probe){
            if(res.statusCode!==200)return fail(unavailable());
            let state;
            try{state=JSON.parse(data)}catch{return fail(unavailable())}
            if(state?.service!=='ashbill-tts')return fail(unavailable());
            return ok(state.disabled===true?'disabled':'online');
          }
          // Preserve the upstream response. Never forward either side's credentials.
          const type=res.headers['content-type']??'';
          if(!/^(application\/json|audio\/[\w.+-]+)(;|$)/i.test(type)||!data.length)return fail(unavailable());
          if(!body && res.statusCode===200){
            try{
              const list=JSON.parse(data)[path==='/v1/voices'?'voices':'data'];
              if(!Array.isArray(list))return fail(unavailable());
            }catch{return fail(unavailable())}
          }
          ok({status:res.statusCode,type,data,cache:res.headers['x-tts-cache']});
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
  return async (path,payload,signal)=>{
    const speech=path==='/v1/audio/speech';
    if(!speech&&path!=='/v1/voices'&&path!=='/v1/models')throw unavailable();
    let retry=false;
    return chooseHome(async()=>{
      if(retry)await wait(probeRetryMs,undefined,{signal});
      retry=true;
      return request('/health',null,probeTimeoutMs,signal);
    },()=>request(path,speech?JSON.stringify(payload):null,speech?cfg.timeoutSeconds*1000:4000,signal));
  };
}
