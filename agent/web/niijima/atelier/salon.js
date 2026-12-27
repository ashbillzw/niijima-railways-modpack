import {thumbURL} from './model-source.mjs';
import {toolRail} from './tool-rail.js';
import {hairComparison} from './hair-comparison.js';
import {category,groups,albumSearch,eyePosition} from './album.mjs';
import {wardrobeChoice} from './salon-choice.mjs';
import {installDirections,installReelTabs} from './layout.mjs';
const $=id=>document.getElementById(id);
const icon=d=>'<svg viewBox="0 0 24 24"><path d="'+d+'"/></svg>';
import {createFolio} from './fold.mjs';
const thumb=item=>thumbURL(item.icon);
const caption=item=>item.name||item.code.toUpperCase()+' · '+item.title+(item.label?.includes('翼')?' · '+item.label:'');

function thumbnail(b,item){
  if(!item.icon&&item.sourceId)return;
  const img=new Image();
  img.alt='';img.draggable=false;
  const eye=item.outfits&&eyePosition(item.id);
  if(eye){
    const crop=document.createElement('span');
    crop.className='portraitCrop';
    b.dataset.team=category(item);
    b.dataset.name=item.name;
    b.setAttribute('aria-description',b.dataset.team);
    crop.append(img);
    b.append(crop);
  }else b.append(img);
  img.onerror=()=>{b.textContent=item.name||item.code.toUpperCase();};
  img.onload=async()=>{
    try{await img.decode();}catch{if(!img.naturalWidth)return;}
    if(eye){
      // Same field of view across sprites. Anchor each image on its own eye line.
      img.style.width=(img.naturalWidth/178*100)+'%';
      img.style.left=(50-100*eye[0]/178)+'%';
      img.style.top='calc(49% - '+(100*eye[1]/178)+'cqw)';
    }
    img.classList.add('ready');
  };
  img.src=thumb(item);
}

function reel(section,pick){
  const strip=section.querySelector('.film'),foot=section.querySelector('.reelFoot');
  const expand=section.querySelector('.reelLabel button');
  expand.innerHTML=icon('M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z')+'全览';
  const nodes=new Map();
  let rows=[],pos=0,timer,drag,last=-Infinity;
  const wrap=k=>(k%rows.length+rows.length)%rows.length;
  function render(){
    const half=Math.min(3,Math.floor((rows.length-1)/2));
    const lo=rows.length<5?-pos:-half,hi=rows.length<5?rows.length-pos-1:half;
    for(const [i,b] of nodes)if(i<pos+lo||i>pos+hi){b.remove();nodes.delete(i);}
    for(let d=lo;d<=hi;d++){
      const k=pos+d,item=rows[wrap(k)];
      let b=nodes.get(k);
      if(!b){
        b=document.createElement('button');
        thumbnail(b,item);
        b.title=caption(item);
        b.setAttribute('aria-label',b.title);
        b.onclick=()=>move(k-pos,true);
        nodes.set(k,b);
        strip.append(b);
      }
      b.style.setProperty('--pos',d);
      b.style.setProperty('--dist',Math.abs(d));
      b.classList.toggle('peripheral',Math.abs(d)>1);
      b.style.zIndex=5-Math.abs(d);
      b.tabIndex=d===0?0:-1;
      b.inert=Math.abs(d)>2;
      b.setAttribute('aria-pressed',d===0);
    }
    foot.querySelector('output').textContent=rows[wrap(pos)].name||rows[wrap(pos)].code.toUpperCase();
    for(const b of foot.querySelectorAll('button'))b.disabled=rows.length<=1;
  }
  function move(step,immediate=false){
    if(!rows.length)return;
    clearTimeout(timer);
    pos+=step;
    if(rows.length<5)pos=wrap(pos);
    render();
    const commit=()=>{timer=null;pick(rows[wrap(pos)]);};
    if(immediate)commit();
    else timer=setTimeout(commit,235);
  }
  for(const [i,b] of [...foot.querySelectorAll('button')].entries()){
    b.innerHTML=icon(i?'M4 12h16m-6-6 6 6-6 6':'M20 12H4m6-6-6 6 6 6');
    b.onclick=()=>move(i?1:-1);
  }
  section.addEventListener('wheel',e=>{
    if(e.ctrlKey||rows.length<2)return;
    e.preventDefault();
    const dx=Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:e.deltaY;
    if(Math.abs(dx)<2||e.timeStamp-last<115)return;
    last=e.timeStamp;
    move(Math.sign(dx));
  },{passive:false});
  strip.onkeydown=e=>{
    if(['ArrowLeft','ArrowRight'].includes(e.key)){
      e.preventDefault();strip.focus();move(e.key==='ArrowLeft'?-1:1);
    }
  };
  strip.onpointerdown=e=>{if(e.button===0)drag=e.clientX;};
  strip.onpointermove=e=>{
    if(drag==null||!e.buttons)return;
    const delta=e.clientX-drag;
    if(Math.abs(delta)>strip.clientWidth*.16){
      strip.setPointerCapture(e.pointerId);
      move(-Math.sign(delta));drag=e.clientX;
    }
  };
  strip.onpointerup=strip.onpointercancel=()=>{drag=null;};
  return {expand,reset(items,value){
    if(timer&&rows===items)return;
    clearTimeout(timer);
    timer=null;
    if(rows!==items){
      strip.replaceChildren();
      rows=items;
      nodes.clear();
      pos=rows.indexOf(value);
    }
    else if(rows[wrap(pos)]!==value)pos=rows.indexOf(value);
    render();
  }};
}

function bubble(event){
  const bounds=event.currentTarget.getBoundingClientRect();
  const x=event.detail?event.clientX:bounds.right-12;
  const y=event.detail?event.clientY:bounds.bottom*.7;
  const orb=document.createElement('div');
  const size=bounds.height*(.42+Math.random()*.45);
  orb.className='soapBubble';
  orb.setAttribute('aria-hidden','true');
  Object.assign(orb.style,{left:x-size/2+'px',top:y-size/2+'px',width:size+'px'});
  document.body.append(orb);
  const drift=bounds.height*(1.5+Math.random()*3);
  const dip=bounds.height*(.25+Math.random()*.85);
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const frames=reduced?[{opacity:.9},{opacity:0}]:[
    {transform:'scale(.12)',opacity:.3,offset:0},
    {transform:'translate(14px,6px) scale(1.06,.94)',opacity:1,offset:.12},
    {transform:'translate('+drift*.45+'px,'+dip+'px) scale(.97,1.03)',offset:.38},
    {transform:'translate('+drift*.82+'px,'+dip*.55+'px) scale(1)',opacity:1,offset:.7},
    {transform:'translate('+drift+'px,'+(-y-size*.5)+'px) scale(1.08)',opacity:0}
  ];
  const anim=orb.animate(frames,{duration:reduced?350:1350+Math.random()*680,easing:'ease-out'});
  anim.onfinish=anim.oncancel=()=>orb.remove();
}

export function initSalon({viewer,idols,load,aliases}){
  for(const element of document.querySelectorAll('#current,.garment,#castStrip output,#album footer output,#album footer small,#exportName,.exportLook span'))element.lang='ja';
  const sampler=$('sampler'),album=$('album'),sheet=$('contactSheet'),search=$('albumSearch'),silk=$('silk');
  const choice=wardrobeChoice();
  let active,mode='',focusReturn,requested,hiddenParts;
  sampler.prepend(document.querySelector('main .identity'));
  const hint=document.createElement('div');
  hint.id='gestureHint';
  for(const [label,d] of [['平移','M5 10V8Q5 2 12 2V10Z'],['旋转','M19 10V8Q19 2 12 2V10Z'],['缩放','M11 5h2v5h-2Z']]){
    hint.insertAdjacentHTML('beforeend','<span>'+icon('M5 9a7 7 0 1 1 14 0v6a7 7 0 0 1-14 0Z').replace('</svg>','<path fill="currentColor" d="'+d+'"/></svg>')+label+'</span>');
  }
  const stage=$('stage');
  stage.append(hint);
  const signature=$('signature');
  let taps=0;
  function stopSpin(){
    taps=0;
    viewer.composition.stopSpin();
  }
  signature.addEventListener('click',e=>{
    bubble(e);
    if(!active||mode||requested||viewer.composition.composing)return;
    if(++taps>=10)viewer.spin();
  });
  // Capture before OrbitControls: a gesture may interrupt the initial reset.
  stage.addEventListener('pointerdown',stopSpin,true);
  stage.addEventListener('wheel',stopSpin,{capture:true,passive:true});
  document.addEventListener('click',e=>{
    if(signature.contains(e.target))return;
    if(e.target.closest('[data-view],.lens button'))stopSpin();
    else if(taps<10&&e.target.closest('button,input'))taps=0;
  },true);
  sampler.addEventListener('wheel',()=>{if(taps<10)taps=0;},{passive:true});
  sampler.addEventListener('keydown',e=>{if(taps<10&&['ArrowLeft','ArrowRight'].includes(e.key))taps=0;});
  // Removing a flyout can expose the canvas without the user moving onto it.
  // Only a fresh movement over the model area should show the hint.
  const hideHint=()=>hint.classList.remove('show');
  stage.addEventListener('pointermove',e=>{
    if(e.buttons||e.pointerType==='touch'||requested)return hideHint();
    const rect=stage.getBoundingClientRect();
    const x=(e.clientX-rect.left)/rect.width;
    if(mode?x<=.36:Math.abs(x-.5)>=.27)return hideHint();
    // Keep the last position and labels until the outgoing hint has faded out.
    hint.classList.toggle('zoomOnly',!!mode);
    hint.classList.add('show');
  });
  stage.addEventListener('pointerleave',hideHint);
  stage.addEventListener('pointerdown',hideHint);
  window.addEventListener('blur',hideHint);
  sampler.hidden=album.hidden=false;
  album.inert=true;
  const miniCast=reel($('castStrip'),choose);
  const miniDress=reel($('dressStrip'),choose);
  const selectReel=installReelTabs(sampler);
  installDirections($('viewPairs'));
  const params=new URLSearchParams(location.search);
  const rims=['line','laurel','opal','ribbon'];
  const rimPreview=params.has('frames');
  const requestedRim=params.get('frames')||params.get('rim');
  document.body.dataset.rim=rims.includes(requestedRim)?requestedRim:({mirror:'laurel',pin:'opal',pearl:'line'})[requestedRim]||'line';
  const folio=createFolio({album,sheet,search,choose,finish:()=>{if(document.body.dataset.sheet==="full")open("");},thumbnail,caption,info,restoreCaption,active:()=>active,aliases});
  let hairPreference;
  const hairMode=new URLSearchParams(location.search).get('hair');
  const pairMode=['pair','compare'].includes(hairMode);
  const changeHair=style=>{
    if(!requested&&active?.outfit.shs&&active.style!==style)load(active.idol,active.outfit,style,false);
  };
  const rail=toolRail(viewer,changeHair,pairMode);
  const compare=pairMode?hairComparison(viewer,changeHair,hairMode==='compare'):null;
  function choose(item){
    if(!active)return;
    const idol=item.outfits?item:active.idol;
    const outfit=item.outfits?choice.match(idol):item;
    if(!item.outfits)choice.select(outfit);
    if(!requested&&idol===active.idol&&outfit===active.outfit)return;
    load(idol,outfit,outfit.shs?(hairPreference??outfit.hair):outfit.hair,false);
  }
  const preview=params.get('album')?.toLowerCase();
  const variants=['a','b','c'];
  let edition=variants.includes(preview)?preview:'a';
  let initial=['cast','dress'].includes(params.get('page'));
  const versions=$('albumVersions');
  versions.hidden=true;
  function switchEdition(next){
    edition=next;
    album.dataset.edition=edition;
    for(const b of versions.children)b.setAttribute('aria-pressed',b.dataset.edition===edition);
    if(mode)populate();
  }
  for(const b of versions.children)b.onclick=()=>switchEdition(b.dataset.edition);
  switchEdition(edition);
  if(rimPreview){
    versions.setAttribute('aria-label','圆框设计对比');
    versions.replaceChildren();
    for(const [i,rim] of rims.entries()){
      const b=document.createElement('button');
      b.textContent='ABCD'[i];
      b.title=['细金边','月桂镜','琉璃徽章','缎带结'][i];
      b.setAttribute('aria-label',b.textContent+' · '+b.title);
      b.setAttribute('aria-pressed',document.body.dataset.rim===rim);
      b.onclick=()=>{
        document.body.dataset.rim=rim;
        for(const t of versions.children)t.setAttribute('aria-pressed',b===t);
      };
      versions.append(b);
    }
  }
  // A sliding sheet should not select the portrait that moved under the pointer.
  function hoverCard(e){
    if(e.pointerType==='touch')return;
    const b=e.target.closest('button[data-item]');
    if(!b){if(sheet.querySelector('.pointed'))clearHover();return;}
    if(b.matches('.pointed'))return;
    clearHover();
    b.classList.add('pointed');
    info(b.albumItem);
  }
  function clearHover(){
    sheet.querySelector('.pointed')?.classList.remove('pointed');
    if(mode)restoreCaption();
  }
  sheet.onpointermove=hoverCard;
  sheet.onpointerleave=clearHover;
  const positions=new Map();
  function open(next,trigger){
    if(!active||mode===next)return;
    if(!mode){
      // Tapping a button on iOS does not necessarily give it focus.
      focusReturn=trigger||document.activeElement;
      hiddenParts=rail.previewAll();
    }else if(!next){
      if(!search.value)positions.set(mode,{item:display(),width:sheet.clientWidth,top:sheet.scrollTop});
      rail.restoreParts(hiddenParts);
      // Closing before a requested model arrives must also restore the replacement.
      if(requested)requested.restoreParts=hiddenParts;
      hiddenParts=null;
    }
    stopSpin();
    hideHint();
    folio.close();
    mode=next;
    const on=!!mode;
    album.inert=!on;
    document.body.classList.toggle('browsing',on);
    for(const el of [sampler,$('viewPairs'),document.querySelector('.tools'),document.querySelector('.lens')])el.inert=on;
    rail.close();
    viewer.composition.transition(on);
    search.value='';search.lang='zh-CN';
    if(on){
      selectReel($(mode+'Strip'));
      if(rimPreview)versions.hidden=mode!=='cast';
      album.dataset.mode=mode;
      $('albumHeading').textContent=mode==='cast'?'角色':'衣装';
      search.setAttribute('aria-label',mode==='cast'?'搜索角色':'搜索衣装');
      populate();
      const saved=positions.get(mode);
      if(saved?.item===display()&&saved.width===sheet.clientWidth)sheet.scrollTop=saved.top;
      $('closeAlbum').focus({preventScroll:true});
    }else{
      clearHover();
      delete album.dataset.keyboard;
      const target=[focusReturn,miniCast.expand,miniDress.expand].find(el=>el?.getClientRects().length);
      target?.focus({preventScroll:true});
    }
  }
  miniCast.expand.onclick=()=>open('cast',miniCast.expand);
  miniDress.expand.onclick=()=>open('dress',miniDress.expand);
  $('closeAlbum').onclick=()=>open('');
  document.addEventListener('keydown',e=>{
    if(mode&&!e.isComposing&&e.key==='Escape'&&!document.querySelector('dialog[open]')){
      if(folio.dismiss()){e.preventDefault();return;}
      if(search.value){search.value='';search.lang='zh-CN';populate();}
      else open('');
      e.preventDefault();
    }
  });
  const display=()=>mode==='cast'?active.idol:active.outfit;
  let captionTimer;
  function restoreCaption(){
    clearTimeout(captionTimer);
    captionTimer=setTimeout(()=>{if(mode)info(display());},85);
  }
  function info(item){
    clearTimeout(captionTimer);
    const out=album.querySelector('output'), value=caption(item); if(out.textContent!==value)out.textContent=value;
    album.querySelector('footer small').textContent=item.name?item.en:active.idol.name;
  }
  // Keep the search field and the close button above the software keyboard.
  const viewport=window.visualViewport;
  function fitSearch(){
    if(!mode||document.activeElement!==search||viewport.scale!==1||innerHeight-viewport.height<80){
      delete album.dataset.keyboard;
      return;
    }
    album.dataset.keyboard=viewport.height<220?'short':'open';
    album.style.setProperty('--search-top',viewport.offsetTop+'px');
    album.style.setProperty('--search-height',viewport.height+'px');
  }
  if(viewport){
    search.addEventListener('focus',fitSearch);
    search.addEventListener('blur',fitSearch);
    viewport.addEventListener('resize',fitSearch);
    viewport.addEventListener('scroll',fitSearch);
  }
  function layout(){
    if(mode!=='cast'||!sheet.childElementCount)return;
    if(getComputedStyle(sheet).overflowY==='auto'){
      // Compact sheets use their own auto-fill columns and variable-height groups.
      sheet.style.removeProperty('grid-template-rows');
      const card=sheet.querySelector(':focus')||(!search.value&&sheet.querySelector('[aria-pressed=true]'));
      if(card){
        const box=card.getBoundingClientRect(),area=sheet.getBoundingClientRect();
        if(box.top<area.top||box.bottom>area.bottom)
          sheet.scrollTop+=box.top-area.top-(area.height-box.height)/2;
      }
      return;
    }
    const bands=[...sheet.children];
    const boxes=bands.map(s=>s.lastElementChild);
    const counts=boxes.map(b=>b.childElementCount);
    const gap=parseFloat(getComputedStyle(boxes[0]).columnGap);
    const between=parseFloat(getComputedStyle(sheet).rowGap);
    const w=sheet.clientWidth-bands[0].firstElementChild.offsetWidth;
    const h=sheet.clientHeight-between*(bands.length-1);
    const ratio=mode==='dress' ? .74 : ({a:1,b:.82,c:1})[edition];
    let best=0,cols=1;
    for(let c=1;c<=Math.max(...counts);c++){
      const n=counts.reduce((sum,m)=>sum+Math.ceil(m/c),0);
      const side=Math.min((w+gap)/c-gap,((h+gap*bands.length)/n-gap)*ratio);
      if(side>best){best=side;cols=c;}
    }
    sheet.style.setProperty('--card-width',best+'px');
    sheet.style.setProperty('--card-height',best/ratio+'px');
    sheet.style.setProperty('--cols',cols);
    sheet.style.gridTemplateRows=counts.map(n=>(Math.ceil(n/cols)*(best/ratio+gap)-gap)+'px').join(' ');
  }
  new ResizeObserver(layout).observe(sheet);
  function populate(){
    if(mode==='dress'){folio.populate();mark();return;}
    sheet.style.gridTemplateRows='';
    const cast=mode==='cast';
    const items=(cast?idols:active.idol.outfits).filter(albumSearch(search.value,aliases));
    sheet.replaceChildren();
    let order=0;
    function card(item,box){
      const b=document.createElement('button');
      b.title=caption(item);
      b.setAttribute('aria-label',b.title);
      b.dataset.item=item.id;
      b.lang='ja';
      b.albumItem=item;
      b.style.setProperty('--order',order++);
      thumbnail(b,item);
      if(cast&&choice.match(item).code!==choice.code){
        b.classList.add('noMatch');
        b.setAttribute('aria-description','无 '+choice.code.toUpperCase()+'，选择后显示首套衣装');
      }
      if(!cast)b.dataset.code=item.code.toUpperCase();
      b.onclick=()=>{
        choose(item);
        if(document.body.dataset.sheet==='full')open('');
      };
      b.onfocus=()=>info(item);
      b.onblur=()=>info(display());
      box.append(b);
    }

    for(const name of groups[mode]){
      const members=items.filter(i=>category(i)===name);
      if(!members.length)continue;
      const band=document.createElement('section');
      band.className='band';
      const title=document.createElement('h3');
      title.textContent=name;
      const box=document.createElement('div');
      box.className='collection';
      members.forEach(item=>card(item,box));
      band.append(title,box);
      sheet.append(band);
    }
    mark();
    sheet.scrollTop=0;
    layout();
  }
  search.oninput=()=>{
    search.lang=/[ぁ-ヿｦ-ﾟ]/.test(search.value)?'ja':'zh-CN';
    populate();
  };
  function mark(){
    if(!mode)return;
    const selected=display();
    if(mode==='dress'){folio.mark(selected,requested?.outfit);return;}
    for(const b of sheet.querySelectorAll('button[data-item]')){
      b.setAttribute('aria-pressed',b.dataset.item===selected.id);
      b.classList.toggle('pending',!!requested&&b.dataset.item===(mode==='cast'?requested.idol:requested.outfit).id);
    }
    info(selected);
  }
  function sync(){
    if(!active)return;
    miniCast.reset(idols,active.idol);
    miniDress.reset(folio.reel(active.idol.outfits,active.outfit),active.outfit);
    mark();
  }
  function reveal(){
    requested=null;
    document.body.classList.remove('changing');
    const entrance=$('entrance');
    if(entrance){
      $('connecting').hidden=true;
      // Finish the original opening transition before reusing the curtain for outfit changes.
      const edges=[...silk.querySelectorAll('div')];
      Promise.allSettled(edges.flatMap(edge=>edge.getAnimations().map(a=>a.finished))).then(()=>{
        entrance.close();
        document.querySelector('main').append(silk,$('error'));
        entrance.remove();
      });
    }
    sync();
    sampler.classList.remove('switching');
  }
  return {
    cover(idol,outfit){
      stopSpin();
      hideHint();
      rail.close();
      requested={idol,outfit};
      silk.querySelector('i').textContent=idol.en;
      silk.querySelector('em').textContent=outfit.code.toUpperCase();
      mark();
      sampler.classList.toggle('switching',!!active&&active.idol!==idol);
      document.body.classList.add('changing');
      // Wait for the two fabric edges, independently of network and PNG decoding.
      const folds=[...silk.querySelectorAll('div')];
      const animations=folds.flatMap(f=>f.getAnimations());
      return Promise.allSettled(animations.map(a=>a.finished)).then(()=>{
        if(animations.length)return new Promise(done=>setTimeout(done,140));
      });
    },
    show(next,data){
      const changed=active?.idol!==next.idol;
      if(active?.outfit===next.outfit&&active.style!==next.style)hairPreference=next.style;
      active=next;
      if(!mode&&requested?.restoreParts)rail.restoreParts(requested.restoreParts);
      rail.show(active,data);
      compare?.(active);
      $('current').querySelector('h1').classList.toggle('long',active.idol.name.length>6);
      if(changed&&mode==='dress'){search.value='';search.lang='zh-CN';populate();}
      reveal();
      if(initial){
        initial=false;
        open(params.get('page')==='dress'?'dress':'cast');
      }
    },
    reveal,choice
  };
}
