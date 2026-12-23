import {readModel} from './model-source.mjs';
const $=id=>document.getElementById(id);
const svg=d=>'<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+d+'"/></svg>';
const lamps=[
  {id:-1,name:'无光影',fill:''},
  {id:0,name:'默认',fill:'<path fill="currentColor" stroke="none" d="M12 3.5a8.5 8.5 0 0 1 0 17Z"/>'},
  {id:2,name:'额外',fill:'<circle cx="12" cy="12" r="8" fill="currentColor"/>'},
];
const symbols={
 '身体及服装':'M8 3 2 6l2 5 3-1v11h10V10l3 1 2-5-6-3a4 4 0 0 1-8 0Z',
 '眼睛':'M2 12Q12-3 22 12 12 27 2 12ZM9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
 '脸部':'M4 10a8 8 0 1 1 16 0c0 6-4.4 11-8 11S4 16 4 10Zm5 0v1m6-1v1m-5 4q2 2 4 0',
 '头发':'M5 20Q1 9 7 5c6-5 14 0 13 9l-1 6-3-3c2-3-1-8-4-10q0 4-6 6l2-4q-4 7 0 8Z',
 '头饰':'M11 11C1-1 1 7 3 15q2 2 8-2m2-2C23-1 23 7 21 15q-2 2-8-2m-2-3h2v4h-2zm0 4-4 6m6-6 4 6',
 '头饰 2':'m12 2 3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1Z',
 '全部显示':'M4 11a8 8 0 1 1 2 7M4 5v6h6',
 fallback:'m12 2 9 5v10l-9 5-9-5V7Zm0 20V12L3 7m9 5 9-5'
};
function decorate(b,label,content){
  b.removeAttribute('title');
  b.setAttribute('aria-label',label);
  b.innerHTML=content;
}
export function toolRail(viewer,changeHair,pairMode){
  let pinned,hover,timer;
  const rows=[];
  const tools=$('exportToggle').parentElement;
  const compact=()=>document.body.matches('[data-format]:not([data-format=desktop])');
  const tapMenu=e=>compact()||e.pointerType==='touch';
  // The original +, reset and − buttons remain in place at every size.
  // Only the small-screen disclosure mirrors the live percentage.
  const scale=$('zoom'),zoom=scale.parentElement,lens=zoom.parentElement;
  const zoomLabel=lens.querySelector('label').textContent;
  const zoomToggle=document.createElement('button');
  zoom.id='zoomControls';
  zoomToggle.id='zoomToggle';
  zoomToggle.setAttribute('aria-controls',zoom.id);
  function syncScale(){
    if(zoomToggle.textContent===scale.textContent)return;
    zoomToggle.textContent=scale.textContent;
    zoomToggle.setAttribute('aria-label',zoomLabel+' '+scale.textContent);
  }
  syncScale();
  new MutationObserver(syncScale).observe(scale,{childList:true});
  zoom.before(zoomToggle);
  const zoomOpen=()=>zoomToggle.getAttribute('aria-expanded')==='true';
  zoomToggle.onclick=()=>zoomToggle.setAttribute('aria-expanded',String(!zoomOpen()));
  const settle=()=>tools.classList.remove('spread');
  // A diagonal path from a portrait to Download leaves the narrow toolbar.
  // Measure the untransformed menu, even while its closing animation is running.
  function trackSpread(e){
    if(!tools.classList.contains('spread')||tools.contains(e.target))return;
    const row=$('styleRow').getBoundingClientRect(),menu=$('styleChoices');
    const dy=Math.abs(e.clientY-(row.top+row.height/2));
    const inPassage=dy<=menu.offsetHeight/2+row.height+8 &&
      e.clientX>=row.right-menu.offsetWidth-8 && e.clientX<=row.right+16;
    if(!inPassage)settle();
  }
  document.addEventListener('pointermove',trackSpread,true);
  document.addEventListener('pointerdown',trackSpread,true);
  document.documentElement.addEventListener('pointerleave',settle);
  window.addEventListener('blur',settle);
  function paint(){
    const selected=hover||pinned;
    for(const row of rows){
      const open=selected===row;
      row.classList.toggle('unfold',open);
      row.classList.toggle('fixed',pinned===row);
      row.firstChild.setAttribute('aria-expanded',open);
      row.lastChild.inert=!open;
    }
  }
  function close(){
    clearTimeout(timer);
    pinned=hover=null;
    zoomToggle.setAttribute('aria-expanded','false');
    paint();
  }
  new MutationObserver(()=>{close();settle();}).observe(document.body,{attributeFilter:['data-format']});
  matchMedia('(max-height:440px)').addEventListener('change',close);
  function flyout(trigger,options,pinnable=false){
    const row=document.createElement('div');
    row.className='railRow';
    trigger.before(row);
    row.append(trigger,options);
    options.classList.add('railChoices');
    options.hidden=false;
    trigger.removeAttribute('title');
    trigger.setAttribute('aria-controls',options.id);
    rows.push(row);
    row.onpointerenter=e=>{
      if(tapMenu(e)||e.buttons)return;
      if(row.id==='styleRow')tools.classList.add('spread');
      clearTimeout(timer);hover=row;paint();
    };
    row.onpointerleave=e=>{
      if(tapMenu(e))return;
      const eager=e.relatedTarget?.closest?.('.tools button,.lens button');
      clearTimeout(timer);
      timer=setTimeout(()=>{if(hover===row){hover=null;paint();}},eager?0:105);
    };
    trigger.onclick=e=>{
      clearTimeout(timer);
      if(pinnable||tapMenu(e)){
        pinned=pinned===row?null:row;
        hover=null;
      }else hover=row;
      paint();
      if(!pinnable&&!e.detail&&!options.inert)options.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
    };
    row.onfocusout=e=>{
      if(!row.contains(e.relatedTarget)&&hover===row&&!row.matches(':hover')){hover=null;paint();}
    };
    return row;
  }
  function dismissOutside(e){
    if(zoomOpen()&&!lens.contains(e.target))close();
    if(tapMenu(e)&&pinned&&!pinned.contains(e.target))close();
  }
  document.addEventListener('pointerdown',e=>{
    dismissOutside(e);
    if(e.target.closest('#exportToggle'))close();
    else if(hover&&!hover.contains(e.target)){hover=null;paint();}
  });
  document.addEventListener('focusin',dismissOutside);
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape'&&zoomOpen()){
      zoomToggle.focus();
      close();e.preventDefault();e.stopImmediatePropagation();
      return;
    }
    if(e.key==='Escape'&&(hover||pinned)){
      const trigger=(hover||pinned).firstChild;
      if(trigger.parentElement.contains(document.activeElement))trigger.focus();
      close();e.preventDefault();e.stopImmediatePropagation();
    }
  },true);

  // Only the collapsed icon changes. Keep each choice at a stable screen position.
  function finishChoice(e,trigger){
    if(!tapMenu(e))return;
    if(!e.detail)trigger.focus({preventScroll:true});
    close();
  }
  let current=lamps[1];
  const discs=[];
  const lampIcon=l=>'<svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/>'+l.fill+'</svg>';
  function lightRow(trigger){
    trigger.removeAttribute('aria-pressed');
    const options=document.createElement('div');
    options.id=trigger.id+'Choices';
    for(const lamp of lamps){
      const b=document.createElement('button');
      decorate(b,lamp.name,lampIcon(lamp));
      b.onclick=e=>{
        finishChoice(e,trigger);
        if(current===lamp)return;
        current=lamp;
        lampsUI();
        viewer.setLight(lamp.id);
      };
      options.append(b);
    }
    const row=flyout(trigger,options);
    row.classList.add('lightRow');
    discs.push({trigger,options});
    return row;
  }
  lightRow($('shade'));
  const albumButton=document.createElement('button');
  albumButton.id='albumLamp';
  document.body.append(albumButton);
  lightRow(albumButton).id='albumLight';
  function lampsUI(){
    for(const {trigger,options} of discs){
      decorate(trigger,'光影 · '+current.name,lampIcon(current));
      lamps.forEach((l,i)=>options.children[i].setAttribute('aria-pressed',l===current));
    }
  }
  lampsUI();
  const parts=$('parts');
  parts.querySelector('strong').remove();
  flyout($('partsToggle'),parts,true);
  decorate($('restore'),'全部显示',svg(symbols['全部显示']));
  let meshes=[];
  $('stage').addEventListener('model-ready',e=>{
    meshes=e.detail.group.children;
    for(const b of $('partList').children){
      const label=b.textContent;
      const d=symbols[label]||symbols[label.replace(/ \d+$/,'')]||symbols.fallback;
      decorate(b,label,svg(d));
    }
  });
  function previewAll(){
    const hidden=new Set();
    for(const mesh of meshes){
      if(!mesh.visible)hidden.add(mesh.userData.partId);
      mesh.visible=true;
    }
    return hidden;
  }
  function restoreParts(hidden){
    if(!hidden.size)return;
    meshes.forEach((mesh,i)=>{
      mesh.visible=!hidden.has(mesh.userData.partId);
      $('partList').children[i].setAttribute('aria-pressed',String(mesh.visible));
    });
    $('stage').dispatchEvent(new Event('parts-changed'));
  }
  if(pairMode){close();return {close,previewAll,restoreParts,show(){}};}

  const trigger=document.createElement('button'),choices=document.createElement('div');
  trigger.id='styleToggle';choices.id='styleChoices';
  $('exportToggle').before(trigger);
  trigger.innerHTML='<i aria-hidden="true"></i>';
  const hair=flyout(trigger,choices);
  hair.id='styleRow';hair.hidden=true;
  const duo=['ch','ca'].map((style,i)=>{
    const b=document.createElement('button'),label=i?'SHS':'通常';
    decorate(b,'切换到'+label,'<img alt=""><small>'+label+'</small>');
    b.onclick=e=>{
      finishChoice(e,trigger);
      changeHair(style);
    };
    choices.append(b);
    return b;
  });
  let active,images,controller,task=0,models;
  function mark(){
    const normal=active.style==='ch';
    trigger.querySelector('i').textContent=normal?'N':'S';
    trigger.setAttribute('aria-label','发型 · '+(normal?'通常':'SHS'));
    duo.forEach((b,i)=>{
      b.setAttribute('aria-pressed',(i===0)===normal);
      const img=b.querySelector('img');
      if(images)img.src=images[i][0];
      else img.removeAttribute('src');
    });
  }
  async function render(){
    const version=++task;
    try{
      const result=await viewer.hairProofs(models,[90]);
      if(version===task){images=result;mark();}
    }catch{ /* Keep both labelled buttons usable when a preview is unavailable. */ }
  }
  async function show(next,data){
    const same=active?.outfit===next.outfit;
    active=next;
    hair.hidden=!active.outfit.shs;
    if(hair.hidden)settle();
    if(same&&images){mark();return;}
    controller?.abort();
    task++;
    images=models=null;
    if(hair.hidden)return;
    mark();
    const {signal}=controller=new AbortController();
    const normal=active.style==='ch';
    try{
      const alt=await readModel(next.outfit.id,normal?'ca':'ch',signal);
      if(signal.aborted)return;
      models=normal?[data,alt]:[alt,data];
      await render();
    }catch{ /* Changing outfits cancels the previous preview request. */ }
  }
  $('stage').addEventListener('lighting-changed',()=>{if(models)render();});
  close();
  return {close(){close();settle();},previewAll,restoreParts,show};
}
