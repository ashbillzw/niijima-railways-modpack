import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
const html=readFileSync('TTS.html','utf8');
const src=html.match(/const files=(\{.*\});/)[1];
const raw=JSON.parse(src).font.split(',')[1];
const codes=new Set(gunzipSync(Buffer.from(raw,'base64')).toString('utf8').split('\n').map(s=>parseInt(s.split(':')[0],16)));
for(const c of new Set(readFileSync('demo.js','utf8'))){
 if(c.codePointAt(0)>127 && !codes.has(c.codePointAt(0)))console.log('missing',c)
}
console.log(codes.size,'font codepoints');
