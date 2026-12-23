import {readModel} from './model-source.mjs';
// Optional paired hairstyle control, with a full-size four-angle proof.
const labels=['正面','左侧','背面','右侧'];
const styles=['ch','ca'];
const names=['通常','SHS'];
const $=id=>document.getElementById(id);
export function hairComparison(viewer,change,initial){
  const panel=document.createElement('div');
  panel.id='hairPair';
  const dialog=document.createElement('dialog');
  dialog.id='hairProof';
  dialog.setAttribute('aria-label','发型四向对比');
  dialog.innerHTML='<header><h2 lang="ja"></h2><button aria-label="关闭发型对比">×</button></header><div class="proofGrid"></div>';
  const grid=dialog.querySelector('.proofGrid');
  dialog.querySelector('button').onclick=()=>dialog.close();
  document.body.append(dialog);
  $('sampler').querySelector('.identity').append(panel);
  let active,angle=1,shots,key,controller;
  const open=document.createElement('button');
  open.textContent='四向对比';
  open.onclick=()=>dialog.showModal();
  const switches=styles.map((style,index)=>{
    const b=document.createElement('button');
    b.innerHTML='<img alt=""><span>'+names[index]+'</span>';
    b.onclick=()=>change(style);
    panel.append(b);
    return b;
  });
  panel.append(open);
  function paint(){
    switches.forEach((b,i)=>{
      b.setAttribute('aria-pressed',styles[i]===active.style);
      if(shots)b.querySelector('img').src=shots[i][angle];
    });
    for(const b of grid.querySelectorAll('button')){
      b.setAttribute('aria-pressed',Number(b.dataset.angle)===angle);
    }
  }
  function render(){
    grid.replaceChildren(document.createElement('i'));
    for(const label of labels){
      const h=document.createElement('span');
      h.textContent=label;grid.append(h);
    }
    shots.forEach((row,i)=>{
      const label=document.createElement('em');
      label.textContent=names[i];grid.append(label);
      row.forEach((url,j)=>{
        const b=document.createElement('button');
        b.dataset.angle=j;
        b.setAttribute('aria-label',names[i]+' · '+labels[j]);
        const img=new Image();
        img.alt='';img.src=url;b.append(img);
        b.onclick=()=>{
          angle=j;paint();dialog.close();
          const head=$('viewPairs').querySelectorAll('[data-frame=head]')[j];
          head.click();
          change(styles[i]);
        };
        grid.append(b);
      });
    });
    paint();
  }
  async function refresh(next,force=false){
    active=next;
    const id=next.outfit.id;
    if(key===id&&!force){paint();return;}
    key=id;
    controller?.abort();
    panel.hidden=!next.outfit.shs;
    if(panel.hidden)return;
    const {signal}=controller=new AbortController();
    shots=null;
    switches.forEach(b=>b.querySelector('img').removeAttribute('src'));
    paint();
    dialog.querySelector('h2').textContent=next.idol.name+' · '+next.outfit.code.toUpperCase();
    grid.textContent='载入中…';
    open.textContent='四向对比';
    open.onclick=()=>dialog.showModal();
    try{
      const models=await Promise.all(styles.map(async style=>{
        return readModel(id,style,signal);
      }));
      if(signal.aborted)return;
      const images=await viewer.hairProofs(models);
      if(signal.aborted)return;
      shots=images;render();
      if(initial&&!dialog.open&&!document.body.classList.contains('browsing'))dialog.showModal();
      initial=false;
    }catch(e){
      if(signal.aborted)return;
      grid.textContent='未能生成发型对比';
      open.textContent='重试对比';
      open.onclick=()=>refresh(active,true);
    }
  }
  $('stage').addEventListener('lighting-changed',()=>{if(active)refresh(active,true);});
  return refresh;
}
