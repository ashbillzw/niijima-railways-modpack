// Camera-facing reference plane. Anchor (0,0,0) in model space, including pan
// and OrbitControls.zoomToCursor. The lines stay behind the transparent WebGL
// canvas, so they never obscure the model or appear in PNG exports.
import {Vector3} from 'three';

export function referenceGrid(stage){
  const layer=document.createElement('canvas');
  layer.className='reference-grid';
  layer.setAttribute('aria-hidden','true');
  layer.style.cssText='position:absolute;inset:0;z-index:-1;pointer-events:none;width:100%;height:100%';
  stage.prepend(layer);
  const ctx=layer.getContext('2d'), origin=new Vector3();
  const fade=document.body.classList.contains('salon');
  let previous='';
  return (camera,dpr)=>{
    const enabled=stage.classList.contains('grid');
    if(!fade)layer.hidden=!enabled;
    if(!enabled)return;
    const w=Math.round(stage.clientWidth*dpr),h=Math.round(stage.clientHeight*dpr);
    if(!w||!h)return;
    // Project after renderer.render has updated the view matrix.
    origin.set(0,0,0).project(camera);
    const ox=(1+origin.x)*w/2,oy=(1-origin.y)*h/2;
    const step=h*camera.projectionMatrix.elements[5]/20; // 0.1 model units
    const theme=document.body.dataset.theme;
    const key=[w,h,ox,oy,step,theme,dpr].join('/');
    if(previous===key)return;
    previous=key;
    if(layer.width!==w)layer.width=w;
    if(layer.height!==h)layer.height=h;
    ctx.clearRect(0,0,w,h);
    ctx.fillStyle=theme==='graphite'?'#dae4f6':theme==='pop'?'#fff':'#6f7984';
    const stroke=Math.max(1,Math.round(dpr));
    function lines(distance,opacity){
      if(distance<4)return;
      ctx.globalAlpha=opacity;
      const x0=ox-Math.ceil(ox/distance)*distance;
      const y0=oy-Math.ceil(oy/distance)*distance;
      for(let x=x0;x<w;x+=distance)ctx.fillRect(Math.round(x),0,stroke,h);
      for(let y=y0;y<h;y+=distance)ctx.fillRect(0,Math.round(y),w,stroke);
    }
    // Reveal subdivisions when zoomed in without moving the existing lines.
    if(step>80*dpr)lines(step/10,Math.min(.115,(step/dpr-80)/400));
    lines(step,theme==='pop'?.45:theme==='graphite'?.075:.15);
    lines(step*5,theme==='graphite'?.085:.14);
    ctx.globalAlpha=.35;
    ctx.fillRect(Math.round(ox),0,stroke,h);
    ctx.fillRect(0,Math.round(oy),w,stroke);
  };
}
