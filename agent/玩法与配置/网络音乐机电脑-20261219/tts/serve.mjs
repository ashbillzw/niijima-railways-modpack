import http from 'node:http';
import {readFileSync} from 'node:fs';
const page=new URL('./TTS.html',import.meta.url);
const server=http.createServer((req,res)=>{
 if(req.headers.host!=='127.0.0.1:18796'||!['GET','HEAD'].includes(req.method)||req.url.split('?')[0]!=='/'){
    res.writeHead(404);res.end();return;
 }
 const html=readFileSync(page);
 res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Content-Length':html.length,'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY'});
 res.end(req.method==='HEAD'?undefined:html);
});
server.listen(18796,'127.0.0.1');
