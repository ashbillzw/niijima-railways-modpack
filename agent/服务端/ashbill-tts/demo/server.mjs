// Start in the installed TTS directory. The browser never receives the API key.
import {createServer} from 'node:http';
import {readFileSync} from 'node:fs';

const host='127.0.0.1:18827';
const endpoint='http://127.0.0.1:18791/v1/';
const files=new Map([['/', ['index.html','text/html']], ['/app.js',['app.js','text/javascript']], ['/style.css',['style.css','text/css']]]);
const server=createServer(async(req,res)=>{
  res.setHeader('Content-Security-Policy',"default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; media-src blob:; img-src data:");
  res.setHeader('Cache-Control','no-store');
  res.setHeader('X-Content-Type-Options','nosniff');
  res.setHeader('Cross-Origin-Resource-Policy','same-origin');
  const fail=code=>res.writeHead(code).end();
  if(req.headers.host!==host || (req.headers.origin && req.headers.origin!=='http://'+host))return fail(403);
  const path=req.url.split('?')[0];
  if(req.method==='GET' && files.has(path)){
    const [file,type]=files.get(path);
    res.writeHead(200,{'Content-Type':type+'; charset=utf-8'});
    return res.end(readFileSync(new URL(file,import.meta.url)));
  }
  const catalog=req.method==='GET' && req.url==='/voices';
  if(!catalog && !(req.method==='POST' && req.url==='/speech'))return fail(404);
  const abort=new AbortController();
  res.on('close',()=>abort.abort());
  try{
    let body;
    if(!catalog){
      if(req.headers.origin!=='http://'+host || req.headers['content-type']!=='application/json')return fail(403);
      const chunks=[];
      let size=0;
      for await(const chunk of req){
        if((size+=chunk.length)>16384)return fail(413);
        chunks.push(chunk);
      }
      let data;
      try{data=JSON.parse(Buffer.concat(chunks))}catch{return fail(400)}
      if(typeof data?.input!=='string'||typeof data?.voice!=='string')return fail(400);
      body=JSON.stringify({input:data.input,voice:data.voice,model:'tts-1',response_format:'wav'});
    }
    const key=readFileSync('var/api.key','utf8').trim();
    const upstream=await fetch(endpoint+(catalog?'voices':'audio/speech'),{
      method:req.method,headers:{authorization:'Bearer '+key,'content-type':'application/json'},
      body,signal:AbortSignal.any([abort.signal,AbortSignal.timeout(catalog?5000:245000)]),redirect:'error'
    });
    const bytes=Buffer.from(await upstream.arrayBuffer());
    if(!upstream.ok)return fail(upstream.status);
    if(!catalog){
      res.setHeader('X-TTS-Cache',upstream.headers.get('x-tts-cache'));
      res.setHeader('X-TTS-Engine',upstream.headers.get('x-tts-engine'));
    }
    res.writeHead(200,{'Content-Type':catalog?'application/json':'audio/wav','Content-Length':bytes.length});
    res.end(bytes);
  }catch{if(!res.destroyed)fail(503)}
});
server.listen(18827,'127.0.0.1',()=>console.log('http://'+host+'/'));
