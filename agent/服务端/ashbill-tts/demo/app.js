'use strict';
const el=id=>document.getElementById(id);
const form=document.querySelector('form'),input=el('input'),submit=el('generate');
const locale=new URLSearchParams(location.search).get('lang');
const [voicesLabel,langLabel,placeholder,generate,working,historyLabel,timeLabel,engineLabel,miss,hit,shared,offline,failed,full]=
  locale==='ja'?['音声','言語','読み上げるテキストを入力','生成','生成中…','試聴履歴','所要時間','エンジン','新規生成','キャッシュ','リクエスト共有','サービスを利用できません','生成に失敗しました','キューがいっぱいです']:
  locale==='en'?['Voice','Language','Enter text to synthesize','Generate','Generating…','History','Time','Engine','Generated','Cached','Shared request','Service unavailable','Generation failed','Queue full']:
  ['音色','语言','输入要合成的文字','生成','生成中…','试听记录','用时','引擎','实时生成','命中缓存','共用请求','服务不可用','生成失败','队列已满'];
if(locale==='ja'||locale==='en')document.documentElement.lang=locale;
el('voicesLabel').textContent=voicesLabel;
el('langLabel').textContent=langLabel;
input.placeholder=placeholder;
input.setAttribute('aria-label',placeholder);
submit.firstElementChild.textContent=generate;
document.querySelector('.records h2').textContent=historyLabel;
const names={miss,hit,shared};
const engines={graph:'SoVITS',cpu:'SoVITS · CPU',qwen:'Qwen3 TTS',irodori:'Irodori'};
const groups=new Map();
const choices=new Map();
let selected,busy=false;
for(let i=0;i<66;i++){
  const line=document.createElementNS('http://www.w3.org/2000/svg','path');
  const h=1+Math.round(21*Math.sin(i*.048)**2*(.19+.81*Math.sin(i*.73)**2)*(.6+.4*Math.cos(i*.24)));
  line.setAttribute('d','M'+(5*i+2)+' '+(24-h)+'v'+2*h);
  el('signal').append(line);
}

function state(){
  el('count').textContent=input.value.length+' / '+input.maxLength;
  submit.disabled=busy||!selected||!/[\p{L}\p{N}]/u.test(input.value);
}
function choice(parent,label,active,click){
  const b=document.createElement('button');
  b.type='button';
  b.textContent=label;
  b.setAttribute('aria-pressed',String(active));
  b.onclick=click;
  parent.append(b);
}
function select(voice){
  selected=voice;
  for(const [i,group] of [...groups.keys()].entries()){
    el('voices').children[i].setAttribute('aria-pressed',String(group===voice.group));
  }
  const items=groups.get(voice.group);
  el('langs').replaceChildren();
  for(const v of items){
    choice(el('langs'),v.language.toUpperCase(),v===voice,e=>{
      selected=v;
      choices.set(v.group,v);
      for(const button of el('langs').children)button.setAttribute('aria-pressed',String(button===e.currentTarget));
    });
  }
  if(items.length===1)el('langs').firstElementChild.disabled=true;
  state();
}
async function load(){
  try{
    const r=await fetch('/voices');
    if(!r.ok)throw Error();
    const {voices}=await r.json();
    if(!voices?.length)throw Error();
    for(const v of voices){
      if(!groups.has(v.group))groups.set(v.group,[]);
      groups.get(v.group).push(v);
    }
    for(const list of groups.values()){
      choice(el('voices'),list[0].name,false,()=>select(choices.get(list[0].group)||list[0]));
    }
    select(voices[0]);
    el('error').textContent='';
  }catch{
    el('error').textContent=offline;
    setTimeout(load,5000);
  }
}
const duration=ms=>(ms/1000).toFixed(2)+' s';
function waveform(canvas,bytes,audio){
  const view=new DataView(bytes);
  let offset=12;
  while(offset+8<=view.byteLength && view.getUint32(offset)!==0x64617461){
    const size=view.getUint32(offset+4,true);
    offset+=8+size+(size%2);
  }
  offset+=8;
  if(offset>=view.byteLength)return;
  const peak=new Array(175).fill(0);
  for(let p=offset;p+1<view.byteLength;p+=2){
    const i=Math.floor((p-offset)*peak.length/(view.byteLength-offset));
    peak[i]=Math.max(peak[i],Math.abs(view.getInt16(p,true)));
  }
  const max=Math.max(1,...peak);
  const ctx=canvas.getContext('2d');
  function paint(){
    ctx.clearRect(0,0,canvas.width,canvas.height);
    const ratio=audio.duration?audio.currentTime/audio.duration:0;
    peak.forEach((v,i)=>{
      const h=Math.round(2+37*Math.sqrt(v/max));
      ctx.fillStyle=i<ratio*peak.length?'#f45129':'#91a4ad';
      ctx.fillRect(i*8,41-h,5,2*h);
    });
  }
  audio.addEventListener('timeupdate',paint);
  paint();
}
function addRecord(voice,text,bytes,elapsed,cache,engine){
  const card=el('record').content.firstElementChild.cloneNode(true);
  const set=(s,t)=>{card.querySelector(s).textContent=t};
  set('strong',voice.name);
  set('.tag',voice.language.toUpperCase());
  set('small',names[cache]);
  set('p',text);
  set('.stats span',engineLabel+'  '+(engines[engine]||engine));
  set('.stats b',timeLabel+'  '+duration(elapsed));
  const audio=card.querySelector('audio');
  audio.src=URL.createObjectURL(new Blob([bytes],{type:'audio/wav'}));
  audio.onplay=()=>document.querySelectorAll('audio').forEach(other=>{if(other!==audio)other.pause()});
  el('history').prepend(card);
  el('total').textContent=el('history').childElementCount;
  waveform(card.querySelector('canvas'),bytes,audio);
}
input.oninput=state;
form.onsubmit=async event=>{
  event.preventDefault();
  if(submit.disabled)return;
  const start=performance.now(),voice=selected,text=input.value.trim();
  busy=true;
  state();
  el('error').textContent='';
  submit.firstElementChild.textContent=working;
  const tick=()=>{el('time').textContent=timeLabel+' '+duration(performance.now()-start)};
  tick();
  const timer=setInterval(tick,50);
  let message=offline;
  try{
    const r=await fetch('/speech',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({voice:voice.id,input:text})});
    message=r.status===429?full:r.status===503?offline:failed;
    if(!r.ok)throw Error();
    const bytes=await r.arrayBuffer(),elapsed=performance.now()-start;
    addRecord(voice,text,bytes,elapsed,r.headers.get('x-tts-cache'),r.headers.get('x-tts-engine'));
  }catch{
    el('error').textContent=message+' · '+duration(performance.now()-start);
  }finally{
    clearInterval(timer);
    el('time').textContent='';
    submit.firstElementChild.textContent=generate;
    busy=false;
    state();
  }
};
load();
