'use strict';
const $ = s => document.querySelector(s);
const icons = {
 search:'M20 20l-5-5 M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0',
 download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',
 open:'M5 9l7-6 7 6M5 15l7 6 7-6',close:'M5 4l7 6 7-6M5 20l7-6 7 6',
 fit:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
 sort:'M3 6h12M3 12h9M3 18h6m6-3 3 3 3-3m-3 3V5',
 undo:'M9 5 3 11l6 6M3 11h11q7 0 7 8',
 edit:'M4 16 16 4l4 4L8 20l-5 1zM13 7l4 4',add:'M5 12h14M12 5v14',
 up:'M5 15l7-7 7 7',down:'M5 9l7 7 7-7',del:'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
 book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14'
};
const ico=name=>'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+icons[name]+'"/></svg>';
document.querySelectorAll('[data-icon]').forEach(b=>b.insertAdjacentHTML('afterbegin',ico(b.dataset.icon)));
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const number=n=>String(n).padStart(2,'0');
const colors=['#177768','#2974a2','#ba652b','#8258a0','#ac4960','#3c7a8c','#8c702c','#507d52','#4467a3','#985b3c','#407778'];
const criteria=['重要性','制作投入','趣味性'];
const score=n=>n.scores[0]*11+n.scores[1]*5+n.scores[2]*4;
const book='服务器教程书', root={id:'',title:book,parent:null,body:''};
const viewport=$('#viewport'), scene=$('#scene'), detail=$('#detail'), search=$('#search');
let original,plan,refs,revision,mode,rows,byId,children,siblings,visible,selected,opened,needle;
let zoom=1,canvasWidth,canvasHeight,boxes,drag,editing,historyStack=[],saving=false,dirty=false,conflict=false;
const views={};
function inline(s){
 return esc(s).replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>')
 .replace(/\[([^\]]+)\]\[([^\]]+)\]/g,(_,label,key)=>refs[key]?'<a rel="noreferrer" target="_blank" href="'+esc(refs[key])+'">'+label+'</a>':label)
 .replace(/\[([^\]]+)\]\(#[^)]+\)/g,'$1');
}
function markdown(s){
 return s.split(/\n\s*\n/).filter(Boolean).map(p=>{
  if(!p.startsWith('|'))return '<p>'+inline(p)+'</p>';
  return '<table>'+p.split('\n').filter((_,i)=>i!==1).map((line,i)=>{
   const tag=i?'td':'th';
   return '<tr>'+line.slice(1,-1).split('|').map(c=>'<'+tag+'>'+inline(c.trim())+'</'+tag+'>').join('')+'</tr>';
  }).join('')+'</table>';
 }).join('');
}
function index(){
 rows=mode==='plan'?plan:original;
 byId=new Map([root,...rows].map(n=>[n.id,n]));
 children=new Map([root,...rows].map(n=>[n.id,[]]));
 rows.forEach(n=>children.get(n.parent).push(n));
 siblings=n=>children.get(n.parent);
 visible=new Set(['']);
 for(const n of rows){
  if(!needle||[n.title,n.body].join(' ').toLowerCase().includes(needle)){
   for(let k=n;k&&!visible.has(k.id);k=byId.get(k.parent))visible.add(k.id);
  }
 }
}
function parents(n){
 const path=[];
 for(let p=byId.get(n.parent);p;p=byId.get(p.parent))path.unshift(p);
 return path;
}
function all(id){
 return children.get(id).flatMap(n=>[n,...all(n.id)]);
}
function tint(n){
 if(!n.id)return '#18383d';
 const ch=parents(n)[1]||n;
 return colors[children.get('').indexOf(ch)%colors.length];
}
function go(key){
 mode=key==='plan'?'plan':'current';
 search.value=needle='';
 index();
 const state=views[mode]??={selected:rows[0]?.id||'',opened:new Set(children.keys())};
 selected=state.selected;opened=state.opened;
 if(!byId.has(selected))selected=rows[0]?.id||'';
 document.querySelectorAll('nav a').forEach(a=>{
  if(a.hash==='#'+mode)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
 });
 $('.manage').hidden=mode!=='plan';
 $('#status').hidden=mode!=='plan';
 render(true);
}
function render(reset=false){
 index();
 if(!byId.has(selected))selected='';
 views[mode].selected=selected;
 $('#undo').disabled=!historyStack.length;
 draw(reset);inspect();
}
function draw(reset){
 scene.replaceChildren();boxes=new Map();
 const edges=[];
 let right=0;
 function measure(n,level){
  const kids=children.get(n.id).filter(v=>visible.has(v.id));
  const unfolded=needle?true:opened.has(n.id);
  const box=document.createElement('div'), color=tint(n);
  box.className='node '+(!level?'root':level===1?'chapter':'leaf')+(n.id===selected?' active':'');
  const width=level===0?182:level===1?244:242;
  box.style.cssText='--accent:'+color+';width:'+width+'px';
  const label=document.createElement('button');
  label.className='label';
  label.innerHTML=(!level?ico('book'):'<span class="index">'+number(siblings(n).indexOf(n)+1)+'</span>')+'<span>'+esc(n.title)+'</span>';
  label.onclick=()=>choose(n.id,true);
  box.append(label);
  if(kids.length){
   const fold=document.createElement('button');
   fold.className='fold';fold.textContent=unfolded?'−':String(kids.length);
   fold.setAttribute('aria-expanded',unfolded);
   fold.setAttribute('aria-label',(unfolded?'− ':'+ ')+n.title);
   fold.onclick=()=>toggle(n.id);
   if(!needle)box.append(fold);
  }else if(n.scores)box.insertAdjacentHTML('beforeend','<small>'+score(n)+'</small>');
  scene.append(box);
  const height=box.offsetHeight;
  const x=!level?0:240+(level-1)*298;
  right=Math.max(right,x+width);
  const list=unfolded?kids.map(k=>measure(k,level+1)):[];
  const span=list.reduce((sum,v)=>sum+v.size+11,-11);
  const v={x,width,height,box,color,list,span,size:Math.max(height,span)};
  boxes.set(n.id,v);return v;
 }
 function place(v,top){
  v.y=top+v.size/2;
  v.box.style.left=v.x+'px';v.box.style.top=(v.y-v.height/2)+'px';
  let offset=v.y-v.span/2;
  for(const child of v.list){
   place(child,offset);
   edges.push({x:v.x+v.width,y:v.y,v:child});
   offset+=child.size+11;
  }
 }
 const tree=measure(root,0);
 place(tree,0);
 canvasHeight=tree.size;canvasWidth=right;
 const lines=edges.map(({x,y,v})=>{
   const mid=x+(v.x-x)*.46;
   const dy=v.y-y,rad=Math.min(12,Math.abs(dy)/2),s=Math.sign(dy);
   const d='M'+x+' '+y+' H'+(mid-rad)+' q'+rad+' 0 '+rad+' '+s*rad+' V'+(v.y-s*rad)+' q0 '+s*rad+' '+rad+' '+s*rad+' H'+v.x;
   return '<path d="'+d+'" fill="none" stroke="'+(x===182?'#93aaa5':v.color)+'" stroke-width="1.8"/><circle cx="'+v.x+'" cy="'+v.y+'" r="3.5" fill="'+v.color+'" stroke="white"/>';
 }).join('');
 scene.insertAdjacentHTML('afterbegin','<svg class="lines" width="'+right+'" height="'+canvasHeight+'" aria-hidden="true">'+lines+'</svg>');
 if(reset)zoom=naturalScale();
 layout();
 if(reset)viewport.scrollTo(0,0);
}
function naturalScale(){
 const w=(viewport.clientWidth-54)/canvasWidth,h=(viewport.clientHeight-150)/canvasHeight;
 return Math.max(viewport.clientWidth<600?.73:.81,Math.min(1.14,w,h));
}
function layout(){
 const w=viewport.clientWidth,h=viewport.clientHeight;
 const padX=Math.max(26,(w-canvasWidth*zoom)/2),padY=Math.max(76,(h-canvasHeight*zoom)/2);
 scene.style.left=padX+'px';scene.style.top=padY+'px';scene.style.transform='scale('+zoom+')';
 $('#bounds').style.width=Math.ceil(canvasWidth*zoom+2*padX)+'px';
 $('#bounds').style.height=Math.ceil(canvasHeight*zoom+2*padY)+'px';
 $('#scale').textContent=Math.round(zoom*100)+'%';
}
function zoomTo(value,x=viewport.clientWidth/2,y=viewport.clientHeight/2){
 const dx=(viewport.scrollLeft+x-scene.offsetLeft)/zoom,dy=(viewport.scrollTop+y-scene.offsetTop)/zoom;
 zoom=Math.min(2,Math.max(.01,value));layout();
 viewport.scrollTo(scene.offsetLeft+dx*zoom-x,scene.offsetTop+dy*zoom-y);
}
function reveal(id){
 const rect=boxes.get(id)?.box.getBoundingClientRect(),v=viewport.getBoundingClientRect();
 if(!rect)return;
 if(rect.left<v.left+15||rect.right>v.right-15)viewport.scrollLeft+=(rect.left+rect.right-v.left-v.right)/2;
 if(rect.top<v.top+65||rect.bottom>v.bottom-60)viewport.scrollTop+=(rect.top+rect.bottom-v.top-v.bottom)/2;
}
function choose(id,expand=false){
 if(!visible.has(id)){needle=search.value='';index()}
 selected=id;
 const path=parents(byId.get(id));
 if(expand&&children.get(id).length)opened.add(id);
 for(const p of path)opened.add(p.id);
 render();reveal(id);
}
function toggle(id){
 if(opened.has(id)){
  opened.delete(id);
  if(parents(byId.get(selected)).some(p=>p.id===id))selected=id;
 }else opened.add(id);
 render();reveal(id);
}
function rating(n){
 return '<div class="score"><div><strong>'+score(n)+'</strong><br>综合排序</div><div class="rating">'+criteria.map((label,i)=>
 '<div><label>'+label+'</label><span class="meter" style="--bar:'+['#167767','#5682ab','#dc8b36'][i]+'">'+[1,2,3,4,5].map(j=>'<i class="'+(j<=n.scores[i]?'on':'')+'"></i>').join('')+'</span><b>'+n.scores[i]+'</b></div>').join('')+'</div></div>';
}
function inspect(){
 const n=byId.get(selected),edit=mode==='plan';
 const related=byId.get(n.related);
 const sources=(n.source||'').split(' ').map(id=>original.find(v=>v.id===id)).filter(Boolean);
 const trail=parents(n),kids=children.get(n.id);
 const seq=n.id?number(siblings(n).indexOf(n)+1):'';
 detail.style.setProperty('--accent',tint(n));
 const btn=(id,icon,title,disabled=false,style='')=>'<button class="'+style+'" id="'+id+'" '+(disabled?'disabled':'')+'>'+ico(icon)+title+'</button>';
 const idx=n.id?siblings(n).indexOf(n):0;
 const options=edit?'<div class="actions row">'+btn('add','add','新增',trail.length>=12,'primary')+
 (n.id?btn('edit','edit','编辑')+btn('up','up','上移',!idx)+btn('down','down','下移',idx===siblings(n).length-1)+btn('remove','del','移除',false,'danger'):'')+'</div>':'';
 detail.innerHTML='<div class="path">'+trail.map(a=>'<button data-id="'+a.id+'">'+esc(a.title)+'</button> / ').join('')+
 (edit?'提纲':'原文')+'</div><div class="detailHead">'+(n.id?'<span class="index">'+seq+'</span>':'')+'<h2>'+esc(n.title)+'</h2></div>'+
 (edit&&n.id?rating(n):'')+'<article>'+(edit?'<p class="note">'+esc(n.body)+'</p>':markdown(n.body))+'</article>'+
 (related?'<button class="outline" data-id="'+related.id+'">'+esc(related.title)+' ›</button>':'')+options+
 (kids.length?'<div class="branch">'+kids.map((v,i)=>'<button data-id="'+v.id+'" style="--accent:'+tint(v)+'"><span class="index">'+number(i+1)+'</span>'+esc(v.title)+'<small>'+(v.scores?score(v):'')+' ›</small></button>').join('')+'</div>':'')+
 sources.map(source=>'<details><summary>原文 · '+esc(source.title)+'</summary><article>'+markdown(source.body)+'</article><button class="outline" data-source="'+source.id+'">现状 ›</button></details>').join('');
 detail.parentNode.scrollTop=0;
 detail.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>choose(b.dataset.id,true));
 if(!edit)return;
 detail.querySelectorAll('[data-source]').forEach(b=>b.onclick=()=>{
  views.current={selected:b.dataset.source,opened:views.current?.opened??new Set(['',...original.map(v=>v.id)])};
  location.hash='current';
 });
 $('#add').onclick=()=>editNode(null);
 if(!n.id)return;
 $('#edit').onclick=()=>editNode(n);
 $('#up').onclick=()=>shift(n,-1);
 $('#down').onclick=()=>shift(n,1);
 $('#remove').onclick=()=>{
  if(!confirm('移除『'+n.title+'』及其子项？'))return;
  const removed=new Set([n,...all(n.id)]);
  change(()=>{plan=plan.filter(v=>!removed.has(v));selected=n.parent});
 };
}
function change(fn){
 historyStack.push({plan:structuredClone(plan),selected});
 if(historyStack.length>100)historyStack.shift();
 fn();changed();
}
function changed(){
 search.value=needle='';index();
 for(const p of parents(byId.get(selected)))opened.add(p.id);
 plan=all('');render();reveal(selected);dirty=true;persist();
}
function shift(n,delta){
 const sib=siblings(n),other=sib[sib.indexOf(n)+delta];
 if(!other)return;
 change(()=>{const i=plan.indexOf(n),j=plan.indexOf(other);[plan[i],plan[j]]=[other,n]});
}
function editNode(n){
 editing=n;
 const form=$('#editForm'),fields=form.elements;
 $('#action').textContent=n?'编辑':'新增';
 fields.title.value=n?.title||'';fields.body.value=n?.body||'';
 const banned=n?new Set([n,...all(n.id)]):new Set();
 const depth=n?Math.max(0,...all(n.id).map(k=>parents(k).length-parents(n).length)):0;
 fields.parent.replaceChildren(...[root,...all('')].filter(p=>!banned.has(p)&&parents(p).length+depth<12)
  .map(p=>new Option('　'.repeat(parents(p).length)+p.title,p.id)));
 fields.parent.value=n?n.parent:selected;
 $('#ratings').innerHTML=criteria.map((c,i)=>'<label>'+c+'<select name="r'+i+'">'+[1,2,3,4,5].map(k=>'<option '+(k===(n?.scores[i]??3)?'selected':'')+'>'+k+'</option>').join('')+'</select></label>').join('');
 $('#editor').showModal();fields.title.focus();
}
$('#cancel').onclick=()=>$('#editor').close();
$('#editForm').onsubmit=e=>{
 e.preventDefault();
 const fields=new FormData(e.target),title=fields.get('title').trim();
 if(!title){e.target.elements.title.focus();return}
 const n=editing||{id:'u'+crypto.randomUUID(),source:''};
 change(()=>{
  if(!editing||n.parent!==fields.get('parent')){
    if(editing)plan.splice(plan.indexOf(n),1);
    plan.push(n);
  }
  Object.assign(n,{title,body:fields.get('body').trim(),parent:fields.get('parent'),scores:criteria.map((_,i)=>Number(fields.get('r'+i)))});
  selected=n.id;
 });
 $('#editor').close();
};
$('#undo').onclick=()=>{
 if(!historyStack.length)return;
 ({plan,selected}=historyStack.pop());changed();
};
$('#rank').onclick=()=>change(()=>plan.sort((a,b)=>score(b)-score(a)));
const storageKey='niijima-guide-recovery';
function status(s,error=false){$('#status').textContent=s;$('#status').classList.toggle('error',error)}
function stash(){
 try{localStorage.setItem(storageKey,JSON.stringify({plan,revision}));return true}catch{return false}
}
async function persist(){
 const backed=stash();
 if(conflict)return status('保存失败',true);
 if(saving)return;
 status('');
 saving=true;
 try{
  while(dirty){
   dirty=false;
   const response=await fetch('/api/book',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({plan,revision})});
   if(!response.ok){conflict=response.status===409;throw Error()}
   revision=(await response.json()).revision;
   if(dirty)stash();
  }
  try{localStorage.removeItem(storageKey)}catch{}
  status('已保存');
 }catch{
  dirty=true;
  status(conflict||!backed?'保存失败':'仅本机暂存',true);
 }finally{saving=false}
}
window.addEventListener('online',()=>{if(dirty)persist()});
$('#status').onclick=()=>{if(dirty)persist()};
$('#export').onclick=()=>{
 const current=mode==='current';
 const raw=current?'# '+book+'\n\n'+all('').map(n=>'#'.repeat(parents(n).length+1)+' '+n.title+'\n\n'+n.body).join('\n\n')+'\n\n'+Object.entries(refs).map(([k,v])=>'['+k+']: '+v).join('\n'):JSON.stringify(all(''),null,2);
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([raw],{type:current?'text/markdown':'application/json'}));a.download=book+(current?'-现状.md':'-完整方案.json');a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
};
$('#expand').onclick=()=>{for(const key of children.keys())opened.add(key);render();reveal(selected)};
$('#collapse').onclick=()=>{search.value=needle='';opened.clear();opened.add('');selected='';render(true)};
$('#minus').onclick=()=>zoomTo(zoom/1.18);
$('#plus').onclick=()=>zoomTo(zoom*1.18);
$('#scale').onclick=()=>zoomTo(1);
$('#fit').onclick=()=>{zoomTo(Math.min(1.4,(viewport.clientWidth-54)/canvasWidth,(viewport.clientHeight-150)/canvasHeight));viewport.scrollTo(0,0)};
search.oninput=()=>{
 needle=search.value.trim().toLowerCase();
 index();
 if(needle)selected=rows.find(n=>n.title.toLowerCase().includes(needle))?.id??rows.find(n=>n.body.toLowerCase().includes(needle))?.id??'';
 else for(const p of parents(byId.get(selected)))opened.add(p.id);
 render(true);reveal(selected);
 if(needle&&visible.size===1)detail.innerHTML='<h2>搜索 · 0</h2>';
};
window.onkeydown=e=>{
 if($('#editor').open)return;
 if(e.key==='/'&&document.activeElement!==search){e.preventDefault();search.focus();search.select()}
 if(e.key==='Escape'&&needle){search.value='';search.oninput()}
 if(mode==='plan'&&(e.ctrlKey||e.metaKey)&&e.key==='z'&&document.activeElement!==search){e.preventDefault();$('#undo').click()}
};
viewport.onpointerdown=e=>{
 if(e.target.closest('button')||e.pointerType!=='mouse'||e.button!==0)return;
 drag=[e.clientX+viewport.scrollLeft,e.clientY+viewport.scrollTop];viewport.setPointerCapture(e.pointerId);viewport.classList.add('pan');
};
viewport.onpointermove=e=>{if(drag)viewport.scrollTo(drag[0]-e.clientX,drag[1]-e.clientY)};
viewport.onlostpointercapture=()=>{drag=null;viewport.classList.remove('pan')};
viewport.addEventListener('wheel',e=>{
 if(!e.ctrlKey&&!e.metaKey)return;
 e.preventDefault();const r=viewport.getBoundingClientRect();zoomTo(zoom*Math.exp(-e.deltaY/400),e.clientX-r.left,e.clientY-r.top);
},{passive:false});
async function start(){
 const res=await fetch('/api/book');
 if(!res.ok)throw Error();
 ({original,refs,plan,revision}=await res.json());
 let backup;
 try{backup=JSON.parse(localStorage.getItem(storageKey))}catch{}
 if(backup?.revision===revision&&Array.isArray(backup.plan)){
   plan=backup.plan;dirty=true;persist();
 }else if(backup)status('保存失败',true);
 else status('已保存');
 function route(){
  go(location.hash.slice(1));
  if(selected&&!boxes.has(selected))choose(selected);
  else reveal(selected);
 }
 window.addEventListener('hashchange',route);route();
 new ResizeObserver(()=>{layout();reveal(selected)}).observe(viewport);
}
start().catch(e=>{console.error(e);$('#status').hidden=false;status('保存失败',true)});
