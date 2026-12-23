import {exportSheet} from './export-sheet.js';
import {Box3, Vector2, Vector3, OrthographicCamera} from 'three';
import {zipSync} from 'three/addons/libs/fflate.module.js';

const $=id=>document.getElementById(id);
let api, group, redraw, shots;
document.addEventListener('viewer-ready',e=>{api=e.detail;});
for(const plate of document.querySelectorAll('.console .rack .casing:not(.perforated),.console main,.console #library')){
  for(let i=0;i<4;i++){
    const screw=document.createElement('i');
    screw.className='bolt b'+i;
    plate.append(screw);
  }
}

function display(){
  const str=$('zoom').textContent.replace('%','').padStart(4,' ');
  const segments=['abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg'];
  const paths=['M3 2H15','M17 4V14','M17 18V28','M3 30H15','M1 18V28','M1 4V14','M3 16H15'];
  $('digits').innerHTML=Array.from(str).map((v,i)=>{
    const on=segments[v]||'';
    return '<g transform="translate('+(14+i*23)+' 0) skewX(-4)">'+paths.map((d,j)=>
      '<path d="'+d+'" stroke="'+(on.includes('abcdefg'[j])?'#ff775c':'#302723')+'" stroke-width="3.1"/>').join('')+'</g>';
  }).join('')+'<text x="108" y="27" fill="#ff775c" font-size="23" font-family="Arial">%</text>';
}
if($('digits')){
  new MutationObserver(display).observe($('zoom'),{childList:true,subtree:true});
  display();
}
function indicators(){
  if($('indicators'))$('indicators').dataset.state=!$('error').hidden?'error':$('status').hidden?'ready':'loading';
  $('exportToggle').disabled=!group||!$('status').hidden;
}
const status = new MutationObserver(indicators);
for(const id of ['status','error'])status.observe($(id),{attributes:true,attributeFilter:['hidden']});
indicators();

function panel(open){
  if(document.body.classList.contains("salon"))return;
  $('parts').hidden=!open;
  $('partsToggle').setAttribute('aria-expanded',String(open));
  if(!$('partsToggle').querySelector('svg'))$('partsToggle').textContent=open?'部件 ▴':'部件 ▾';
}
$('partsToggle').onclick=()=>panel($('parts').hidden);
document.addEventListener('pointerdown',e=>{
  if(!e.target.closest('#parts,#partsToggle,#stage'))panel(false);
});
document.addEventListener('keydown',e=>{if(e.key==='Escape')panel(false);});
function partName(name){
  if(/^body$/i.test(name))return '身体及服装';
  if(/hair/i.test(name))return '头发';
  if(/eye/i.test(name))return '眼睛';
  if(/face/i.test(name))return '脸部';
  if(/acc|_ac\d/i.test(name))return '头饰';
  return name;
}
$('stage').addEventListener('model-ready',e=>{
  group=e.detail.group;
  redraw=e.detail.draw;
  $('partList').replaceChildren();
  const names=group.children.map(m=>partName(m.name)),counts={};
  group.children.forEach((mesh,i)=>{
    const label=names[i],b=document.createElement('button');
    b.className='key';
    b.title=mesh.name;
    counts[label]=(counts[label]||0)+1;
    // An accessory may be the only one on one outfit and the first of two on another.
    mesh.userData.partId=label+'#'+counts[label];
    b.textContent=label+(names.indexOf(label)!==names.lastIndexOf(label)?' '+counts[label]:'');
    b.setAttribute('aria-pressed','true');
    b.onclick=()=>{
      mesh.visible=!mesh.visible;
      b.setAttribute('aria-pressed',String(mesh.visible));
      $('stage').dispatchEvent(new Event('parts-changed'));
    };
    $('partList').append(b);
  });
  $('restore').onclick=()=>{
    if(group.children.every(mesh=>mesh.visible))return;
    group.children.forEach((mesh,i)=>{
      mesh.visible=true;
      $('partList').children[i].setAttribute('aria-pressed','true');
    });
    $('stage').dispatchEvent(new Event('parts-changed'));
  };
  indicators();
});
$('stage').addEventListener('parts-changed',()=>redraw());

// Render all four directions in a common frame without altering the orbit camera.
const directions=[['正面','front',0],['左侧','left',90],['背面','back',180],['右侧','right',-90]];
function capture(portrait=false,pixels=portrait?512:2048,views=directions){
  const {renderer,scene}=api, size=renderer.getSize(new Vector2()), ratio=renderer.getPixelRatio();
  const box=new Box3().setFromObject(group),center=box.getCenter(new Vector3());
  const extent=box.getSize(new Vector3()), side=Math.max(extent.x,extent.y,extent.z)*.55;
  const radius=portrait?extent.y*.215:side;
  if(portrait)center.set(0,box.max.y-radius*.86,0);
  const cam=new OrthographicCamera(-radius,radius,radius,-radius,.01,30);
  try{
    renderer.setPixelRatio(1);

    renderer.setSize(pixels,pixels,false);
    return views.map(([name,file,deg])=>{
      const a=deg*Math.PI/180;
      cam.position.set(4*Math.sin(a),0,4*Math.cos(a)).add(center);
      cam.lookAt(center);
      renderer.render(scene,cam);
      return {name,file,url:renderer.domElement.toDataURL('image/png')};
    });
  }finally{
    renderer.setSize(size.x,size.y,false);
    renderer.setPixelRatio(ratio);
    redraw();
  }
}
if(document.body.classList.contains('studio')){
  let lastGroup;
  const refresh=()=>{
    if(!group||lastGroup===group||document.body.dataset.theme!=='atelier')return;
    lastGroup=group;
    const pairs=document.querySelectorAll('.viewPair');
    for(const [i,s] of capture(true).entries()){
      for(const img of pairs[i].querySelectorAll('img'))img.src=s.url;
    }
  };
  // Model replacement and part restoration can land in the same frame.
  let pending=0;
  function scheduleRefresh(){
    if(pending)return;
    pending=requestAnimationFrame(()=>{pending=0;refresh();});
  }
  $('stage').addEventListener('model-ready',scheduleRefresh);
  for(const event of ['lighting-changed','parts-changed']){
    $('stage').addEventListener(event,()=>{lastGroup=null;scheduleRefresh();});
  }
  window.addEventListener('hashchange',scheduleRefresh);
}
if(document.body.classList.contains('salon')){
  exportSheet({capture,directions,zipSync,model:()=>group?.userData.glb,visible:()=>group?.children.some(m=>m.visible)});
}else{
const box=$('exportBox');
$('exportToggle').onclick=()=>{
  const visible=group.children.some(m=>m.visible);
  $('exportName').textContent=visible?Array.from($('current').children,x=>x.textContent).join(' · '):'请先在部件面板显示至少一个部件';
  $('proofs').replaceChildren();
  $('download').disabled=!visible;
  if(visible){
    shots=capture();
    for(const s of shots){
      const fig=document.createElement('figure'),img=document.createElement('img');
      img.src=s.url;img.alt=s.name;fig.append(img,s.name);$('proofs').append(fig);
    }
  }
  box.showModal();
};
$('cancelExport').onclick=()=>box.close();
box.onclose=()=>{shots=null;$('proofs').replaceChildren();};
$('download').onclick=()=>{
  const files={};
  for(const s of shots)files[s.file+'.png']=Uint8Array.from(atob(s.url.split(',')[1]),c=>c.charCodeAt(0));
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([zipSync(files,{level:0})],{type:'application/zip'}));
  const shs=!$('hairbar').hidden&&$('shs').getAttribute('aria-pressed')==='true';
  a.download=$('current').querySelector('h1').textContent+'_'+$('current').querySelector('small').textContent.split(' ')[0]+(shs?'_SHS':'')+'_四面图.zip';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),60000);
  box.close();
};
}
