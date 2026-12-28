import {homeClient} from '../relay.mjs';
import {Runtime} from '../runtime.mjs';
import {readFileSync,writeFileSync,mkdtempSync,unlinkSync,rmdirSync,existsSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {randomBytes} from 'node:crypto';
import https from 'node:https';
import net from 'node:net';
import {once} from 'node:events';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {setTimeout as wait} from 'node:timers/promises';
const dir=mkdtempSync(join(tmpdir(),'tts-route-'));
process.on('exit',()=>{
 for(const file of ['cert.pem','key.pem','token'])if(existsSync(join(dir,file)))unlinkSync(join(dir,file));
 rmdirSync(dir);
});
const exe=process.env.OPENSSL??'openssl';
execFileSync(exe,['req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1','-keyout','key.pem','-out','cert.pem'],{cwd:dir,windowsHide:true,stdio:'ignore'});
const pem=readFileSync(join(dir,'cert.pem'));
const token=randomBytes(32).toString('hex');
writeFileSync(join(dir,'token'),token);
// The relay only needs a valid WAV header and nonempty samples, no private model.
const wav=Buffer.alloc(46);
wav.write('RIFF');wav.writeUInt32LE(38,4);wav.write('WAVEfmt ',8);
wav.writeUInt32LE(16,16);wav.writeUInt16LE(1,20);wav.writeUInt16LE(1,22);
wav.writeUInt32LE(32000,24);wav.writeUInt32LE(64000,28);
wav.writeUInt16LE(2,32);wav.writeUInt16LE(16,34);wav.write('data',36);wav.writeUInt32LE(2,40);
const directory='{"voices":[{"id":"future-zh","extra":123}],"revision":42}';
let scenario,posted=0,voice;
const mock=https.createServer({key:readFileSync(join(dir,'key.pem')),cert:pem},async(req,res)=>{
 if(req.headers.authorization!=='Bearer '+token){res.writeHead(401);res.end();return}
 if(req.url==='/health'){
  if(scenario==='offline'){res.writeHead(503);res.end();return}
  res.end(JSON.stringify({service:'ashbill-tts',disabled:scenario==='off',pending:4}));return;
 }
 if(req.url==='/v1/voices'||req.url==='/v1/models'){
  res.setHeader('Content-Type','application/json');
  res.end(req.url==='/v1/voices'?directory:'{"data":[]}');return;
 }
 posted++;
 res.setHeader('Content-Type','audio/wav');
 let body='';
 for await(const chunk of req)body+=chunk;
 voice=JSON.parse(body).voice;
 if(scenario==='full'){res.writeHead(429);res.end();return}
 if(scenario==='slow'){await wait(400);res.end(wav);return}
 if(scenario==='cut'){req.socket.destroy();return}
 await wait(50);
 res.end(wav);
});
mock.listen(0,'127.0.0.1');
await once(mock,'listening');
const cfg={home:{origin:'https://127.0.0.1:'+mock.address().port,ca:'cert.pem',keyFile:'token'},timeoutSeconds:0.2,model:'gpt-sovits-v2proplus',voice:'shizuka'};
const send=homeClient(cfg,join(dir,'config.json'));
const signal=new AbortController().signal;
const call=(client=send,voice='shizuka')=>client('/v1/audio/speech',{voice,input:'テスト'},signal);
try{
 scenario='queued';assert.deepEqual((await call()).data,wav);
 scenario='off';assert.equal(await call(),null);
 for(scenario of ['offline','full','slow','cut'])await assert.rejects(call());
 assert.equal(posted,4);
 const runtime=new Runtime({...cfg,role:'relay',engine:'cpu',maxPending:2,cacheMiB:1,
   home:{...cfg.home,mandarin:true}},join(dir,'config.json'));
 try{
  assert.deepEqual(runtime.voices.map(v=>v.id),['shizuka']);
  scenario='queued';
  assert.equal((await send('/v1/voices',null,signal)).data.toString(),directory);
  assert.equal((await send('/v1/models',null,signal)).data.toString(),'{"data":[]}');
  await call(runtime.home,'future-zh');
  assert.equal(voice,'future-zh');
  scenario='off';
  assert.equal(await send('/v1/voices',null,signal),null);
  await assert.rejects(runtime.speak('上海',signal,{voice:'shizuka-zh'}),{code:'voice_unavailable'});
  assert.equal(runtime.worker,undefined);
 }finally{await runtime.close()}
 writeFileSync(join(dir,'token'),'x'.repeat(32));
 await assert.rejects(call(homeClient(cfg,join(dir,'config.json'))));
}finally{mock.close();await once(mock,'close')}
assert.equal(await call(),null);
let attempts=0;
const silent=net.createServer(socket=>{attempts++;socket.resume()});
silent.listen(0,'127.0.0.1');
await once(silent,'listening');
try{
 const silentCfg={...cfg,home:{...cfg.home,origin:'https://127.0.0.1:'+silent.address().port}};
 const probe=homeClient(silentCfg,join(dir,'config.json'));
 const start=performance.now();
 assert.equal(await call(probe),null);
 const ms=Math.round(performance.now()-start);
 assert.equal(attempts,2);
 assert.ok(ms>=1050 && ms<2000,'silent probes took '+ms+' ms');
 console.log('silent probes',attempts,ms,'ms');
 assert.throws(()=>homeClient({...silentCfg,probeTimeoutMs:0},join(dir,'config.json')));
}finally{silent.close()}
console.log('Loopback TLS: queue, config off, 503, 429, timeout, disconnect, 401, absent listener OK');
