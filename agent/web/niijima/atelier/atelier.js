import jp from './fonts/jp.woff2';
import sc from './fonts/sc.woff2';
import roman from './fonts/roman.woff2';
import italic from './fonts/italic.woff2';
import lettering from './fonts/GreatVibes-Regular.ttf';
import copperplate from './logos/atelier-copperplate.png';
import ribbon from './logos/atelier-ribbon.png';
if(document.body.classList.contains('salon')){
  for(const [family,bytes,style='normal'] of [['Atelier JP',jp],['Atelier SC',sc],['Atelier Roman',roman],['Atelier Roman',italic,'italic']]){
    const font=new FontFace(family,bytes,{style});
    document.fonts.add(font);
    font.load().catch(console.error);
  }
}
const face=new FontFace('Great Vibes',lettering);
face.load().then(f=>document.fonts.add(f)).catch(()=>{});
const $=id=>document.getElementById(id);
const signature=$('signature'), box=$('namesBox');
const marks=box.querySelectorAll('.marks button');
function mark(i){
  const svg=signature.querySelector('svg');
  svg.style.display=i===3?'none':'block';
  if(i!==3){
    const icon=marks[i].querySelector('svg');
    svg.setAttribute('viewBox',icon.getAttribute('viewBox'));
    svg.innerHTML=icon.innerHTML;
  }
  marks.forEach((b,j)=>b.setAttribute('aria-pressed',i===j));
}
marks.forEach((b,i)=>b.onclick=()=>mark(i));
mark(2);
const names=[
  ['Atelier','设计工作室'],
  ['Silhouette','剪影'],
  ['Étoffe','布料'],
  ['Galerie','画廊'],
  ['Vestiaire','衣橱'],
  ['Muse','缪斯']
];
function menu(open){
  box.hidden=!open;
  signature.setAttribute('aria-expanded',String(open));
}
function choose(index){
  signature.querySelector('.swash')?.remove();
  signature.querySelector('span').hidden=false;
  box.querySelectorAll('.lettering button').forEach(b=>b.setAttribute('aria-pressed','false'));
  signature.querySelector('span').textContent=names[index][0];
  box.querySelectorAll('.titles button').forEach((b,i)=>b.setAttribute('aria-pressed',i===index));
}
function installLettering(designs){
  designs.forEach(({name,url,ratio},i)=>{
    const swash=document.createElement('span');
    swash.className='swash';
    swash.title=name;
    swash.style.aspectRatio=ratio;
    swash.style.backgroundImage='url('+url+')';
    const option=document.createElement('button');
    option.setAttribute('aria-label',name);
    option.append(swash);
    box.querySelector('.lettering').append(option);
    option.onclick=()=>{
      signature.querySelector('.swash')?.remove();
      const original=signature.querySelector('span');
      original.hidden=true;
      original.after(swash.cloneNode(true));
      box.querySelectorAll('.lettering button,.titles button').forEach(b=>b.setAttribute('aria-pressed',b===option));
      menu(false);
    };
    if(i===0)option.click();
  });
}
names.forEach(([name,def],i)=>{
  const b=document.createElement('button');
  b.innerHTML='<span>'+name+'</span><small>'+def+'</small>';
  b.onclick=()=>{choose(i);menu(false);};
  box.querySelector('.titles').append(b);
});
const types=box.querySelectorAll('.typeChoice button');
types.forEach((b,i)=>b.onclick=()=>{
  if(signature.querySelector('.swash'))choose(0);
  document.body.classList.toggle('serif',i===1);
  types.forEach((item,j)=>item.setAttribute('aria-pressed',i===j));
});
signature.onclick=()=>menu(box.hidden);
choose(0);
installLettering([
  {name:'Atelier · 铜版花体',url:copperplate,ratio:'2.95'},
  {name:'Atelier · 星芒缎带',url:ribbon,ratio:'2.84'}
]);
if(document.body.classList.contains('salon')){
  const lockup=document.createElement('button');
  lockup.id='signature';
  lockup.type='button';
  lockup.setAttribute('aria-label','Atelier MLTD');
  lockup.append(...signature.children);
  lockup.querySelector('.swash').removeAttribute('title');
  signature.replaceWith(lockup);
  box.remove();
}else document.addEventListener('pointerdown',e=>{if(!e.target.closest('.wordmark'))menu(false);});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){menu(false);}});
addEventListener('hashchange',()=>menu(false));
const drawer=$('library');
function updateDrawer(){
  drawer.inert=document.body.classList.contains('fold');
  if(document.body.classList.contains("salon"))return;
  if(document.body.dataset.edit){
    const anchor=$('partsToggle').getBoundingClientRect();
    $('parts').style.left=Math.max(10,Math.min(innerWidth-235,anchor.x>innerWidth/2?anchor.right-218:anchor.x))+'px';
    $('parts').style.top=anchor.top>innerHeight/2?'auto':anchor.bottom+6+'px';
    $('parts').style.bottom=anchor.top>innerHeight/2?innerHeight-anchor.top+6+'px':'auto';
  }else $('parts').removeAttribute('style');
}
new MutationObserver(updateDrawer).observe(document.body,{attributes:true,attributeFilter:['class','data-edit']});
$('partsToggle').addEventListener('click',updateDrawer);
addEventListener('resize',updateDrawer);
drawer.addEventListener('transitionend',e=>{if(e.propertyName==='transform')updateDrawer();});
updateDrawer();
document.querySelectorAll('.angles button').forEach((b,i)=>{
  b.setAttribute('aria-label',b.title);
  const pair=document.createElement('div');
  pair.className='viewPair';
  for(const frame of ['body','head']){
    const view=document.createElement('button');
    view.dataset.view=b.dataset.view;
    view.dataset.frame=frame;
    view.setAttribute('aria-label',b.title+(frame==='head'?'头部':'全身'));
    view.innerHTML=frame==='head'?'<span><img alt="" draggable="false"></span>':'<img alt="" draggable="false">';
    if(frame==='body')view.insertAdjacentHTML('beforeend',`<svg class="gilt" viewBox="0 0 200 246" aria-hidden="true">
      <path d="M1 228V100a99 99 0 1 1 198 0v128q-17 0-17 17H18q0-17-17-17Z"/>
      <path d="M6 223V100a94 94 0 0 1 188 0v123q-15 1-17 17H23q-2-16-17-17Z"/>
      <g transform="translate(100 2)" class="crest">
        <path d="M0 0C-29 -26-28 10 0 1Q-3 10-15 14Q-4 14 0 3Q4 14 15 14Q3 10 0 1C28 10 29 -26 0 0Z"/>
        <circle r="2.5" fill="currentColor"/>
      </g>
      <path d="M17 230Q12 217-4 216M14 226Q-2 231 7 238Q14 242 14 226Q28 233 22 239Q15 245 14 226M183 230Q188 217 204 216M186 226Q202 231 193 238Q186 242 186 226Q172 233 178 239Q185 245 186 226"/>
    </svg>`);
    else view.insertAdjacentHTML('beforeend','<svg class="magnify" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="6"/><path d="m15 15 6 6M7 10h6m-3-3v6"/></svg>');
    pair.append(view);
  }
  $('viewPairs').append(pair);
  b.insertAdjacentHTML('beforeend','<svg class="viewIcon" aria-hidden="true" viewBox="0 0 24 24"><g transform="rotate('+(-i*90)+' 12 12)"><circle cx="12" cy="12" r="8.6" stroke-dasharray="1 3"/><path d="M6 6a8.6 8.6 0 0 1 12 0" stroke-width="2.6"/><path d="m9 14 3-6 3 6Z" fill="currentColor"/></g></svg>');
});
if(new URLSearchParams(location.search).get('gallery')==='1'){
  document.addEventListener('viewer-ready',()=>document.body.classList.add('fold'),{once:true});
}
