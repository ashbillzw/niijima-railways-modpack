import {readModel,catalogURL,thumbURL} from './model-source.mjs';
import {createViewer} from './viewer.js';
import {initSalon} from './salon.js';
let salon;
const $=id=>document.getElementById(id);
const list=$('outfits'), picker=$('picker');
const narrow=matchMedia(document.body.classList.contains('console')?'(max-width:900px)':'(max-width:800px)');
let viewer, idols, cached, browsing, active, category='全部', team='全部', onlyCache=false, ticket=0, request;
const label=(b,on)=>b.setAttribute('aria-pressed',String(on));
const fold=on=>document.body.classList.toggle('fold',on);
const key=(outfit,style)=>outfit.id+'-'+style;
const saved=o=>cached.has(key(o,'ch'))||cached.has(key(o,'ca'));
const filterText=s=>s.normalize('NFKC').toLowerCase().replace(/\s/g,'');
// Keep the in-game display names while allowing simplified Chinese searches.
const aliases={
 '004yuk':'萩原雪步','005yay':'高槻弥生','007ior':'水濑伊织','008tak':'四条贵音',
 '010azu':'三浦梓','011ami':'双海亚美','013hib':'我那霸响','017kth':'田中琴叶',
 '018ele':'岛原埃琳娜 岛原艾莲娜','020meg':'所惠美','021mat':'德川茉莉 德川祭',
 '023aka':'野野原茜','025roc':'洛可 伴田路子','027say':'高山纱代子','028ari':'松田亚利沙',
 '031tom':'天空桥朋花','032emi':'艾米莉 斯图亚特 艾蜜莉','033sih':'北泽志保',
 '034ayu':'舞滨步','035hin':'木下日向','038chz':'二阶堂千鹤','037nao':'横山奈绪',
 '039kon':'马场木实 马场木美','040tam':'大神环','041fuk':'丰川风花','042miy':'宫尾美也',
 '043nor':'福田法子','045kar':'筱宫可怜','046rio':'百濑莉绪','048rei':'北上丽花',
 '050jul':'茱莉亚 朱莉娅','052kao':'樱守歌织','201xxx':'诗花','204xxx':'宫本芙蕾德莉卡','205xxx':'一之濑志希'
};
const src=thumbURL;
const text=(el,value)=>{el.textContent=value;};
function empty(parent,str){
  const item=document.createElement('p');
  item.className='empty';
  text(item,str);
  parent.append(item);
}
function chooseFilter(id,selected){
  for(const b of $(id).children) label(b,b.textContent===selected);
}
function portrait(idol){
  $('photo').src=src(idol.icon);
  text($('idolName'),idol.name);
  text($('roman'),idol.en);
}
const observer=new IntersectionObserver(entries=>{
  for(const entry of entries) if(entry.isIntersecting && entry.target.isConnected){
    const img=entry.target;
    img.src=img.dataset.url;
    observer.unobserve(img);
  }
},{root:list,rootMargin:'80px 0px'});
function markCards(){
  for(const b of list.querySelectorAll('button')){
    label(b,b.dataset.id===active?.outfit.id);
    b.querySelector('i').hidden=!saved({id:b.dataset.id});
    b.classList.remove('pending');
  }
  text($('cacheText'),new Set([...cached].map(k=>k.slice(0,-3))).size+' 套已缓存');
}
function clothes(){
  const q=filterText($('query').value);
  const rows=browsing.outfits.filter(o=>{
    if(onlyCache&&!saved(o))return false;
    if(category==='Another'?!o.variant:category==='其他'?!['其他','日常'].includes(o.kind):category!=='全部'&&category!==o.kind)return false;
    return filterText(o.title+' '+o.code+' '+o.kind+(o.variant?' another'+o.variant:'')).includes(q);
  });
  chooseFilter('categories',category);
  label($('cached'),onlyCache);
  text($('count'),rows.length+' 套');
  observer.disconnect();list.replaceChildren();list.scrollTop=0;
  if(!rows.length)empty(list,onlyCache?'当前筛选下没有缓存服装':'没有匹配的服装');
  for(const o of rows){
    const b=document.createElement('button');
    b.dataset.id=o.id;
    b.title=o.title+' · '+o.code.toUpperCase()+(o.variant?' · Another '+o.variant:'');
    b.setAttribute('aria-label',b.title);
    b.innerHTML='<span class="thumb"><img alt=""><em></em><i hidden title="已缓存"><svg viewBox="0 0 20 20"><path d="m4 10 4 4 8-9"/></svg></i></span><span class="caption"></span>';
    const img=b.querySelector('img');
    img.dataset.url=src(o.icon);
    img.onerror=()=>img.parentNode.classList.add('missing');
    img.onload=()=>img.parentNode.classList.remove('missing');
    text(b.querySelector('em'),o.code.toUpperCase());
    text(b.querySelector('.caption'),o.title);
    b.onclick=()=>{
      if(img.parentNode.classList.contains('missing'))img.src=img.dataset.url;
      const style=onlyCache&&!cached.has(key(o,o.hair))?(o.hair==='ch'?'ca':'ch'):o.hair;
      salon?.choice.select(o);
      load(browsing,o,style);
    };
    list.append(b);
    observer.observe(img);
  }
  markCards();
}
function browse(idol){
  browsing=idol;portrait(idol);
  $('query').value='';category='全部';onlyCache=false;
  clothes();
}
function people(){
  const q=filterText($('idolQuery').value);
  chooseFilter('teams',team);
  const rows=idols.filter(i=>(team==='全部'||team===({1:'Princess',2:'Fairy',3:'Angel',5:'EX'})[i.type])&&
    filterText([i.name,aliases[i.id],i.ruby,i.en,i.en.split(' ').reverse().join(''),i.id].join(' ')).includes(q));
  text($('idolCount'),rows.length+' 位');
  const box=$('portraits');
  box.replaceChildren();box.scrollTop=0;
  for(const i of rows){
    const b=document.createElement('button');
    b.innerHTML='<span class="portrait"><img alt=""></span><span class="caption"></span>';
    b.querySelector('img').src=src(i.icon);
    b.querySelector('.portrait').classList.add('t'+i.type);
    text(b.querySelector('.caption'),i.name);
    label(b,i===browsing);
    b.title=i.name+' · '+i.id;
    if(i.outfits.some(saved)){
      b.classList.add('offline');
      b.title+=' · 有本地缓存';
    }
    b.onclick=()=>{
      picker.close();
      if(i===browsing&&active?.idol===i)return;
      browse(i);
      const o=i.outfits.find(saved)||i.outfits[0];
      load(i,o,cached.has(key(o,o.hair))||!saved(o)?o.hair:o.hair==='ch'?'ca':'ch',false);
    };
    box.append(b);
  }
  if(!rows.length)empty(box,'没有匹配的角色');
}
const connectionError='加载失败，请检查连接后重试';
function error(message,retry){
  $('status').hidden=true;
  $('error').hidden=false;
  text($('error').querySelector('span'),message);
  const button=$('error').querySelector('button');
  button.onclick=retry;
  if($('entrance'))button.focus({preventScroll:true});
}
async function load(idol,outfit,style,close=true){
  const n=++ticket;
  const entering=!!$('entrance');
  const covered=salon?.cover(idol,outfit);
  request?.abort();
  request=entering?null:new AbortController();
  $('error').hidden=true;
  const local=cached.has(key(outfit,style));
  text($('status'),(local?'读取缓存':'下载并解析')+' · '+idol.name+' / '+outfit.code.toUpperCase());
  $('status').hidden=false;
  for(const b of list.querySelectorAll('button'))b.classList.toggle('pending',b.dataset.id===outfit.id);
  if(close&&narrow.matches)fold(true);
  try{
    const signal=request?.signal??AbortSignal.timeout(90000);
    const data=await readModel(outfit.id,style,signal);
    if(n!==ticket)return;
    await viewer.show(data,()=>n===ticket,active?.idol!==idol,covered);
    if(n!==ticket)return;
    active={idol,outfit,style};
    cached.add(key(outfit,style));
    if(!salon)try{localStorage.setItem('mltd.selection',key(outfit,style));}catch{}
    if(salon&&browsing!==idol)browse(idol);
    text($('current').querySelector('h1'),idol.name);
    const title=outfit.code.toUpperCase()+'  ·  '+outfit.title;
    text($('current').querySelector('small'),title);
    $('current').title=title;
    document.title=idol.name+' · '+outfit.title+' | MLTD';
    $('hairbar').hidden=!outfit.shs;
    label($('normal'),style==='ch'); label($('shs'),style==='ca');
    text($('note'),data.notes.join(' · '));
    $('status').hidden=true;
    markCards();
    salon?.show(active,data);
  }catch(e){
    if(n!==ticket)return;
    if(covered)await covered;
    if(n!==ticket)return;
    // No previous model to fall back to on entry. Retry only the failing GLB.
    if(!entering)salon?.reveal();
    markCards();
    const offline=e.message==='Failed to fetch'||e.name==='TimeoutError';
    error(offline||!e.message?connectionError:e.message,()=>load(idol,outfit,style));
  }
}
async function readCatalog(){
  $('error').hidden=true;
  try{
    const response=await fetch(catalogURL,{signal:AbortSignal.timeout(90000)});
    if(!response.ok)throw Error();
    const data=await response.json();
    if(!data.idols?.length||!data.idols.every(i=>i.id&&i.name&&i.outfits?.length&&
      i.outfits.every(o=>o.id&&typeof o.code==='string')))throw Error();
    idols=data.idols;
    cached=new Set(data.cached);
  }catch{
    return error(connectionError,readCatalog);
  }
  return setup().catch(initializationError);
}
async function setup(){
  let last;
  try{last=localStorage.getItem('mltd.selection');}catch{}
  if(viewer.composition){
    const params=new URLSearchParams(location.search);
    const target=params.get('look')?.toLowerCase(), name=params.get('idol')?.toLowerCase();
    const initial=idols.find(i=>i.id===name||Number(i.id.slice(0,3))===Number(name))||idols.find(i=>i.id==='014mir');
    const pick=initial.outfits.find(r=>r.code===target||r.sourceId===target)||initial.outfits.find(r=>r.code==='ss201')||initial.outfits[0];
    last=pick.id+'-'+(params.get('hair')==='ca'?'ca':'ch');
    salon=initSalon({viewer,idols,load,aliases});
  }
  const [id,code,hair]=(last||'015siz-ss001-ch').split('-');
  const i=idols.find(v=>v.id===id)||idols[0];
  const o=i.outfits.find(v=>v.code===code)||i.outfits[0];
  salon?.choice.select(o);
  browse(i);
  list.querySelector('[data-id="'+o.id+'"]')?.scrollIntoView({block:'nearest',inline:'nearest',container:'nearest'});
  $('choose').onclick=()=>{
    team='全部';$('idolQuery').value='';
    people();picker.showModal();$('idolQuery').focus();
  };
  $('closePicker').onclick=()=>picker.close();
  picker.onclick=e=>{
    if(e.target===picker){const r=picker.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)picker.close();}};
  $('idolQuery').oninput=people;
  $('query').oninput=clothes;
  $('cached').onclick=()=>{onlyCache=!onlyCache;clothes();};
  for(const b of $('categories').children)b.onclick=()=>{category=b.textContent;clothes();};
  for(const b of $('teams').children)b.onclick=()=>{team=b.textContent;people();};
  $('collapse').onclick=()=>fold(true);
  $('expand').onclick=()=>fold(false);
  $('normal').onclick=()=>load(active.idol,active.outfit,'ch');
  $('shs').onclick=()=>load(active.idol,active.outfit,'ca');
  narrow.onchange=e=>fold(e.matches);
  await load(i,o,hair==='ca'&&o.shs?'ca':'ch');
}
function initializationError(e){
  error('初始化失败：'+e.message,()=>location.reload());
}
try{
  fold(narrow.matches);
  viewer=createViewer();
  document.dispatchEvent(new CustomEvent('viewer-ready',{detail:viewer}));
  readCatalog();
}catch(e){initializationError(e);}
