const scenarios=['hot','cold','queue','backup','failure'];
const requestScenario=new URLSearchParams(location.search).get('scene');
let scenario=scenarios.includes(requestScenario)?requestScenario:defaultScene;
const demoText=sampleText;
const demoTitle=sampleTitle;
const waitStages={
 hot:[['voice',300,.27]],
 cold:[['warm',7200,.27],['voice',360,.27]],
 queue:[['queue',4800,0],['voice',1200,.27]],
 backup:[['warm',700,.27],['fallback',1100,.27],['voice',3150,.27]],
 failure:[['warm',700,.27],['fallback',1100,.27],['voice',1750,.27],['error',0,.27]]
};
const finishStages=[['encode',380,.62],['burn',360,.88]];
const memo=new Map();
function clearStamp(){
 if(!source?.tts || job)return;
 fields[2].value='';
 source.prepared=false;
}
fields[0].addEventListener('input',()=>{clearStamp();draw()});
function cancelSpeech(){
 if(!job?.speech)return;
 job=null;hint='';drag=null;draw();
}
function speakDemo(){
 if(!canCraft()||job||failure)return;
 const text=fields[0].value.trim();
 const name=fields[1].value.trim();
 const old=memo.get(text);
 const input=inv[0];
 const route=old?[finishStages[1]]:[...waitStages[scenario],...finishStages];
 const speaker=source;
 const task=job={speech:true,start:performance.now(),fast:!!old,progress:0};
 hint='';drag=null;pressed=null;
 const sec=old?.sec??Math.max(1,Math.round([...text].length/6.5));
 const id=old?.id??++counter;
 function step(now){
  if(job!==task)return; if(task.pausedAt!==undefined){requestAnimationFrame(step);return}
  if(inv[0]!==input||!input||input.ro||inv[1]||speaker!==source){cancelSpeech();return}
  let elapsed=now-task.start;
  for(const [key,ms,level] of route){
   if(key==='error'){fields[2].value='';return failJob(messages.error)}
   if(key==='encode'||key==='burn')fields[2].value=String(sec);
   if(elapsed<ms){
    task.message=generating;
    task.progress=key==='burn'?level+(1-level)*elapsed/ms:key==='encode'?level+.26*elapsed/ms:level;
    draw();
    requestAnimationFrame(step);
    return;
   }
   elapsed-=ms;
  }
  inv[1]={name,id,n:1,sec,ro};
  if(!--input.n)inv[0]=null;
  memo.set(text,{sec,id});
  source.prepared=true;
  job=null;draw();
 }
 step(task.start);
}
function loadScene(scene,run){
 scenario=scene;
 job=null;clearFailure();memo.clear();
 document.activeElement?.blur();
 hand=null;drag=null;pressed=null;hover=-1;hint='';
 if(source)choose(null);
 fields.forEach(f=>{f.value='';f.dataset.off=0;});
 previous=null;setLock(false);
 inv=slots.map(()=>null);
 inv[0]={n:2};inv[2]={n:8};inv[3]={n:1};inv[4]={n:1,id:'demo',name:'试音 - 新島',sec:8,ro:false};
 choose({tts:true,name:demoTitle,draft:''});
 fields[0].value=demoText;
 document.querySelectorAll('[data-scene]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.scene===scenario)));
 if(run)speakDemo();else draw();
}
function openDemo(){
 document.querySelectorAll('[data-scene]').forEach(b=>b.onclick=()=>loadScene(b.dataset.scene,true));
 const replay=document.getElementById('replay');
 if(replay)replay.onclick=()=>loadScene(scenario,true);
 loadScene(scenario,false);
 const draft=source;
 const play=()=>{if(document.hidden)return;document.removeEventListener('visibilitychange',play);if(draft===source&&!job&&!failure&&fields[0].value===demoText&&fields[1].value===demoTitle)speakDemo()};
 if(document.hidden)document.addEventListener('visibilitychange',play);else play();
}
