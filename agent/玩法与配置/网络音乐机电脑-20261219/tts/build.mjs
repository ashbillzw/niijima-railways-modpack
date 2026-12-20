import {readFileSync,writeFileSync} from 'node:fs';
const src=process.argv[2]||new URL('../B1.html',import.meta.url);
let html=readFileSync(src,'utf8').replaceAll('\r\n','\n');
function patch(find,replace) {
  if(html.split(find).length!==2) throw Error('Check B1 anchor: '+find);
  html=html.replace(find,()=>replace);
}
const file=name=>readFileSync(new URL(name,import.meta.url),'utf8').replaceAll('\r\n','\n');
patch('if(source?.tts)return false;',String.raw`if(source?.tts)return /[\p{L}\p{N}]/u.test(fields[0].value) && [...fields[0].value].length<=400;`);
patch('if(source){burnSource();return}',"if(source?.tts){speakDemo();return}\n if(source){burnSource();return}");
patch('if(job&&!job.fast&&job.progress<.5)','if(job&&!job.speech&&!job.fast&&job.progress<.5)');
patch('tts.disabled=pick.disabled=back.disabled=busy;','tts.disabled=pick.disabled=busy;back.disabled=busy&&!job?.speech;');
patch("if(source.tts)return;","if(source.tts){if(job)paintArrow(g,arrowStyle,job);return;}");
patch('const action=failure||','const action=job?.message||failure||');
patch("if(job||reading)return;\n if(e.key==='Escape'){","if(job?.speech&&e.key==='Escape'){cancelSpeech();return}\n if(job||reading)return;\n if(e.key==='Escape'){");
patch('if(pressed!==null&&hand){','if(!job&&pressed!==null&&hand){');
patch('back.onclick=()=>{sound();','back.onclick=()=>{sound();if(job?.speech){cancelSpeech();return}');
patch('entry.value=source.draft;', 'entry.maxLength=32500;entry.value=source.draft;');
patch("entry.setAttribute('data-speech','');","entry.maxLength=400;entry.setAttribute('data-speech','');");
patch("ready=true;fit();document.body.dataset.ready='yes';","ready=true;fit();openDemo();document.body.dataset.ready='yes';");
patch('</script></html>',file('demo.js')+'\n'+file('flow.js')+'\n'+file('visibility.js')+'\n</script></html>');
patch('</style>',file('demo.css')+'\n</style>');
patch('<div id="panel">',file('bar.html')+'\n<div id="panel">');
patch('const k=Math.min((innerHeight-16)/216,(innerWidth-12)/176);','const k=Math.min((innerHeight-84)/186,(innerWidth-20)/176);');
new Function(html.slice(html.indexOf('<script>')+8,html.indexOf('</script>')));
writeFileSync(new URL('./TTS.html',import.meta.url),html.trimEnd()+'\n');
