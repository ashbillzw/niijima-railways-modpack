const $=id=>document.getElementById(id), body=$('body'),title=$('title'),menu=$('menu'),statusLine=$('status');
const shapes={
 down:'M6 9l6 6 6-6',plus:'M12 5v14M5 12h14',undo:'M9 5 3 11l6 6M3 11h11c5 0 7 3 7 8',
 redo:'m15 5 6 6-6 6m6-6H10c-5 0-7 3-7 8',
 copy:'M9 8h10q2 0 2 2v9q0 2-2 2H9q-2 0-2-2v-9q0-2 2-2ZM4 16H3V5q0-2 2-2h10v1',
 export:'M12 3v12m-5-5 5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4',
 break:'M20 5v7q0 3-3 3H4m5-5-5 5 5 5',choose:'M5 13l5 5L20 6',
 dice:'M6 3h12q3 0 3 3v12q0 3-3 3H6q-3 0-3-3V6q0-3 3-3ZM7.5 7.5h.4M16 7.5h.4M12 12h.4M7.5 16h.4M16 16h.4'
};
function icon(k){return '<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.9" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="'+shapes[k]+'"/></svg>'}
for(const el of document.querySelectorAll('[data-icon]')){
 el.innerHTML=icon(el.dataset.icon);if(el.title)el.setAttribute('aria-label',el.title);
}
const options=[1,2,3,4].map((n,i)=>{
 const el=document.createElement('div');el.className='row';
 el.innerHTML='<button class="key" aria-keyshortcuts="'+n+'">'+n+'</button><textarea spellcheck="false" rows="1" maxlength="4000" aria-label="'+n+'"></textarea><button class="reword">reword</button><button class="choose" aria-label="'+n+'">'+icon('choose')+'</button>';
 $('rows').append(el);
 for(const b of el.querySelectorAll('.key,.choose'))b.onclick=()=>pick(i);
 el.querySelector('.reword').onclick=()=>act('reword',{index:i});
 return el.querySelector('textarea');
});
const id=new URLSearchParams(location.search).get('doc')||'c17';
let s=null,pending={},writing=false,busy=false,timer,notice='',connected=true,composing=false,epoch=0;
const backup='zhuju.pending.'+id;
function size(t){
 t.style.height='0';t.style.height=t.scrollHeight+'px';
 if(t===body){
   let count=0;
   for(const ch of t.value)if(!/\s/u.test(ch))count++;
   $('chars').textContent=count+' 字';
 }
}
function resize(){[body,...options].forEach(size)}
function note(){
 const error=connected?'':(Object.keys(pending).length?'保存失败，正在重试':'连接中断，正在重试');
 const message=notice||error||(s?.waiting&&!options.some(t=>t.value)?'等下一组…':'');
 if(statusLine.textContent===message)return;
 if(message==='等下一组…'){
   statusLine.innerHTML='等下一组<span class="dots">…<i></i><i></i><i></i></span>';
 }else statusLine.textContent=message;
}
const rewordSelection=$('reword-selection');
function selectionChanged(){
 rewordSelection.disabled=busy||!s||composing||!!(s.slot&&!s.selection)
   ||!body.value.slice(body.selectionStart,body.selectionEnd).trim();
}
body.addEventListener('select',selectionChanged);
document.addEventListener('selectionchange',selectionChanged);
rewordSelection.onmousedown=e=>e.preventDefault();
rewordSelection.onclick=()=>{
 const {value,selectionStart:a,selectionEnd:b}=body;
 // Textarea offsets count UTF-16 units. The document store slices Unicode code points.
 const start=[...value.slice(0,a)].length;
 act('select',{start,end:start+[...value.slice(a,b)].length});
};
function controls(){
 const off=busy||!s;
 selectionChanged();
 $('undo').disabled=off||!s?.undo;$('redo').disabled=off||!s?.redo;
 for(const b of ['copy','export','break'])$(b).disabled=off||!body.value;
 $('reroll').disabled=off;$('new').disabled=off;
 for(let t of options){
   t.parentElement.querySelectorAll('button').forEach(b=>b.disabled=off||(s.selection&&body.value!==s.body)||!t.value.trim());
 }
 note();
}
function showChoices(){
 options.forEach((t,i)=>{if(t.value!==s.options[i])t.value=s.options[i]});
 const source=s.reword||(s.selection?s.slot:'');
 $('count').textContent=source||(s.slot?'$ · ':'')+'第 '+s.n+' 句';
 $('count').title=source;
}
function render(next){
 s=next;epoch++;
 title.value=s.title;document.title=(s.title?s.title+' · ':'')+'逐句';
 if(body.value!==s.body)body.value=s.body;
 showChoices();resize();controls();
}
function queueEdit(t){
 if(!s)return;
 if(t===body)pending.body=t.value;
 else if(t===title)pending.title=t.value;
 else pending.options=options.map(x=>x.value);
 epoch++;controls();
 localStorage.setItem(backup,JSON.stringify({rev:s.rev,edit:pending}));
 clearTimeout(timer); if(!composing)timer=setTimeout(flush,140)
}
for(const t of [title,body,...options]){
 t.addEventListener('compositionstart',()=>{composing=true});
 t.addEventListener('compositionend',()=>{composing=false;queueEdit(t)});
 t.oninput=()=>{if(t!==title)size(t);queueEdit(t)};
 t.addEventListener('blur',()=>{if(!composing)flush()});
}
async function post(data){
 const r=await fetch('/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),keepalive:JSON.stringify(data).length<14000});
 if(!r.ok&&r.status!==409)throw Error(r.status);
 return {conflict:r.status===409,next:await r.json()}
}
let activeSave;
function flush(){
 if(writing)return activeSave;
 if(!s||!Object.keys(pending).length||composing)return Promise.resolve(true);
 writing=true;
 activeSave=(async()=>{
   try{
    while(Object.keys(pending).length){
     const sent={...pending};
     const {next,conflict}=await post({op:'edit',id,rev:s.rev,...sent});
     if(conflict){
       if(next.request!==s.request){
          localStorage.setItem(backup+'.'+s.rev,JSON.stringify({edit:pending,before:s}));
          pending={};localStorage.removeItem(backup);render(next);return false
       }
       const local={...pending};render(next);
       if(local.options)options.forEach((t,i)=>t.value=local.options[i]);
       if('title'in local)title.value=local.title;
       if('body'in local)body.value=local.body;
       resize();continue
     }
     const slotChanged=next.slot!==s.slot;
     s=next;
     for(const k of Object.keys(sent))if(pending[k]===sent[k])delete pending[k];
     if(slotChanged&&!pending.options){showChoices();resize()}
     if(!Object.keys(pending).length)localStorage.removeItem(backup);
     else localStorage.setItem(backup,JSON.stringify({rev:s.rev,edit:pending}));
    }
    connected=true;return true
   }catch(e){connected=false;clearTimeout(timer);timer=setTimeout(flush,1300);return false}
   finally{writing=false;controls()}
 })();
 return activeSave
}
async function act(op,params={}){
 if(!s||busy||composing)return;
 const selection=s.selection;
 busy=true;epoch++;[body,title,...options].forEach(t=>t.readOnly=true);
 controls();
 try{
   if(!await flush())return;
   if(selection&&!s.selection&&['pick','reword'].includes(op))return;
   const {next,conflict}=await post({id,rev:s.rev,op,...params});
   if(op==='new'){location.assign('/?doc='+next.id+'#new');return}
   connected=true;render(next);document.activeElement.blur();
   if(!conflict&&!selection&&['pick','break','redo'].includes(op))body.scrollTop=body.scrollHeight;
 }catch(e){connected=false}
 finally{busy=false;[body,title,...options].forEach(t=>t.readOnly=false);controls()}
}
function pick(i){if(options[i].value.trim())act('pick',{index:i})}
for(let name of ['new','undo','redo','break'])$(name).onclick=()=>act(name);
$('reroll').onclick=()=>{const r=$('reroll');r.classList.remove('roll');void r.offsetWidth;r.classList.add('roll');act('reroll')};
$('copy').onclick=async()=>{
 try{await navigator.clipboard.writeText(body.value)}catch{body.select();if(!document.execCommand('copy'))return;body.blur()}
 notice='已复制';note();setTimeout(()=>{notice='';note()},1100);
};
$('export').onclick=()=>{
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([body.value],{type:'text/plain;charset=utf-8'}));
 a.download=(title.value.trim()||id)+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),900);
};
function closeMenu(){menu.hidden=true;$('docs').setAttribute('aria-expanded','false')}
$('docs').onclick=async()=>{
 if(!menu.hidden)return closeMenu();
 if(!await flush())return;
 const docs=await (await fetch('/docs')).json();
 menu.replaceChildren();
 for(const item of docs){
    const b=document.createElement('button');
    b.textContent=item.title||item.id;if(item.id===id)b.className='current';
    b.onclick=async()=>{if(await flush())location.assign('/?doc='+item.id)};
    menu.append(b)
 }
 menu.hidden=false;$('docs').setAttribute('aria-expanded','true')
};
document.addEventListener('click',e=>{if(!e.target.closest('.switch'))closeMenu()});
document.addEventListener('keydown',e=>{
 if(composing||e.isComposing||e.keyCode===229||e.altKey||e.repeat)return;
 if(e.key==='Escape'){closeMenu();document.activeElement.blur();return}
 if(!menu.hidden||busy||!s)return;
 if(e.target.matches('input,textarea')){
   if(e.key==='Enter'&&!e.shiftKey&&options.includes(e.target)){e.preventDefault();pick(options.indexOf(e.target))}
   if(e.key==='Enter'&&e.target===title)title.blur();
   return
 }
 if(e.ctrlKey||e.metaKey){
   if(e.key.toLowerCase()==='z'){e.preventDefault();$(e.shiftKey?'redo':'undo').click()}
   return
 }
 if('1234'.includes(e.key)&&e.key.length===1)pick(+e.key-1);
 if(e.key.toLowerCase()==='r')$('reroll').click()
});
async function poll(){
 try{
   if(writing||busy||composing||Object.keys(pending).length)return;
   const seq=epoch;
   const r=await fetch('/state?doc='+encodeURIComponent(id)+'&rev='+(s?.rev||0));
   if(!r.ok)throw Error(r.status);
   const next=await r.json();
   if(seq!==epoch||busy||writing||composing)return;
   connected=true;
   if(next){
     const first=!s;render(next);
     if(first){
       const cached=JSON.parse(localStorage.getItem(backup)||'null');
       if(cached?.rev===s.rev){pending=cached.edit;render({...s,...pending});flush()}
       if(location.hash==='#new'){title.focus();history.replaceState(null,'',location.pathname+location.search)}
     }
   }
   note()
 }catch(e){connected=false;note()}
 finally{setTimeout(poll,!connected?1300:document.hidden?1800:s?.waiting?260:1000)}
}
window.addEventListener('resize',resize);
window.addEventListener('pagehide',flush);
document.addEventListener('visibilitychange',()=>{if(document.hidden)flush()});
document.fonts.ready.then(resize);
controls();poll();
