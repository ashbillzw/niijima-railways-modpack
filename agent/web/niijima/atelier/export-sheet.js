const $=id=>document.getElementById(id);
const nextFrame=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
const saveIcon='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 3v12m-5-5 5 5 5-5M4 14v6h16v-6"/></svg>';
function bytes(s){
  return Uint8Array.from(atob(s.url.split(',')[1]),c=>c.charCodeAt(0));
}
function save(data,type,name){
  const url=URL.createObjectURL(new Blob([data],{type}));
  const a=document.createElement('a');
  a.href=url;
  a.download=name;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(url),60000);
}
export function exportSheet({capture,directions,zipSync,model,visible}){
  const box=$('exportBox'),trigger=$('exportToggle');
  const params=new URLSearchParams(location.search);
  box.dataset.layout=params.get('export')==='b'?'side':'wide';
  box.setAttribute('aria-label','导出四面图');
  box.innerHTML=`
    <button id="cancelExport" aria-label="关闭导出"><svg viewBox="0 0 24 24"><path d="M5 5l14 14M19 5 5 19"/></svg></button>
    <div class="exportTitle">
      <div class="folioName"></div>
      <h2 id="exportName"></h2>
      <div class="exportLook"><em></em><span></span></div>
    </div>
    <div class="proofs" id="proofs"></div>
    <div role="status" id="exportMessage" hidden></div>
    <div class="exportFoot"><button id="download">${saveIcon}保存 ZIP</button></div>`;
  let ticket=0,base;
  const message=$('exportMessage'),proofs=$('proofs'),download=$('download');
  function error(text){
    message.hidden=false;
    message.textContent=text;
  }
  function dismiss(){
    if(!box.open||box.classList.contains('leaving'))return;
    ticket++;
    box.classList.add('leaving');
    Promise.allSettled(box.getAnimations().map(a=>a.finished)).then(()=>{
      box.close();
      box.classList.remove('leaving');
      proofs.replaceChildren();
    });
  }
  $('cancelExport').onclick=dismiss;
  box.oncancel=e=>{e.preventDefault();dismiss();};
  box.onclick=e=>{
    if(e.target!==box)return;
    const r=box.getBoundingClientRect();
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dismiss();
  };
  async function generate(view){
    if(box.hasAttribute('aria-busy'))return;
    const id=ticket;
    box.setAttribute('aria-busy','true');
    await nextFrame();
    if(id!==ticket)return;
    try{
      if(view){
        save(bytes(capture(false,2048,[view])[0]),'image/png',base+'_'+view[1]+'.png');
      }else{
        const files={};
        if(model())files[base+'.glb']=model();
        for(const s of capture())files[s.file+'.png']=bytes(s);
        save(zipSync(files,{level:0}),'application/zip',base+'_四面图.zip');
        dismiss();
      }
    }catch{error('导出失败，请重试');}
    finally{box.removeAttribute('aria-busy');}
  }
  download.onclick=()=>generate();
  trigger.onclick=()=>{
    if(box.open)return;
    const id=++ticket;
    const name=$('current').querySelector('h1').textContent;
    const [code,...title]=$('current').querySelector('small').textContent.split(/\s+·\s+/);
    const shs=!$('hairbar').hidden&&$('shs').getAttribute('aria-pressed')==='true';
    base=name+'_'+code+(shs?'_SHS':'');
    box.querySelector('.folioName').textContent=$('roman').textContent;
    $('exportName').textContent=name;
    box.querySelector('em').textContent=code+(shs?' · SHS':'');
    box.querySelector('.exportLook span').textContent=title.join(' · ');
    box.removeAttribute('aria-busy');
    message.hidden=true;
    proofs.replaceChildren();
    download.disabled=true;
    const origin=trigger.getBoundingClientRect();
    box.showModal();
    const w=box.offsetWidth;
    const left=box.dataset.layout==='wide'?(innerWidth-w)/2:innerWidth-w-innerWidth*.028;
    box.style.setProperty('--dx',origin.x+origin.width/2-left-w/2+'px');
    box.style.setProperty('--dy',origin.y+origin.height/2-innerHeight/2+'px');
    if(!visible()){error('请先显示至少一个部件');return;}
    // Animate a lightweight preview. Full-size transparent PNGs are made only on request.
    nextFrame().then(()=>{
      if(ticket!==id)return;
      try{
        for(const [i,s] of capture(false,640).entries()){
          const b=document.createElement('button'),img=new Image();
          img.src=s.url;img.alt='';
          b.style.setProperty('--index',i);
          b.setAttribute('aria-label','保存'+s.name+' PNG');
          b.onclick=()=>generate(directions[i]);
          b.append(img);
          b.insertAdjacentHTML('beforeend',saveIcon);
          proofs.append(b);
        }
        download.disabled=false;
      }catch{error('预览失败，请重新打开导出窗口');}
    });
  };
  if(params.get('proof')==='1'){
    const watch=new MutationObserver(()=>{
      if(trigger.disabled)return;
      watch.disconnect();
      trigger.click();
    });
    watch.observe(trigger,{attributes:true,attributeFilter:['disabled']});
  }
}
