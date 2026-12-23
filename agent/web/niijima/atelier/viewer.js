import * as T from 'three';
import {modelOrbit} from './model-orbit.mjs';
import {salonCamera} from './salon-camera.mjs';
import {referenceGrid} from './reference-grid.js';

const el = id => document.getElementById(id);
const decode = (s, Type = Float32Array) => s instanceof Type?s:new Type(Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer);
const flat = {value:false}, lighting={value:0};

function makeMaterial(group, textures) {
  const {main,extra,alpha} = group;
  const eyes = main.includes('_eye');
  const hair = main.endsWith('_hair');
  const skin = main.includes('_face') || eyes;
  // Approximate the two detail layers without requiring the Unity shaders.
  return new T.ShaderMaterial({
    uniforms:{
      baseMap:{value:textures[main]}, highlight:{value:textures[extra] || textures[main]},
      flatMode:flat,lighting
    },
    side:alpha || group.cut ? T.DoubleSide : T.FrontSide,
    transparent:alpha, depthWrite:!alpha,
    vertexShader:`
      attribute vec2 detail;
      varying vec2 baseUV,detailUV;
      varying vec3 n;
      void main(){
        baseUV=uv;
        detailUV=detail;
        n=normalMatrix*normal;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      uniform sampler2D baseMap,highlight;
      uniform bool flatMode;
      uniform int lighting;
      varying vec2 baseUV,detailUV;
      varying vec3 n;
      void main(){
        vec4 color=texture2D(baseMap,baseUV);
        if(color.a<${group.cut && !alpha ? '.45' : '.02'}) discard;
        ${alpha ? '' : 'color.a=1.;'}
        if(!flatMode){
          vec3 N=normalize(n)*(gl_FrontFacing ? 1. : -1.);
          float light=dot(N,normalize(vec3(-.35,.68,.8)));
          float rim=pow(1.-clamp(N.z,0.,1.),3.);
          vec3 tone=vec3(mix(.73,1.,smoothstep(-.27,.42,light)));
          if(lighting==1){
            // Frontal softbox, very gentle warm roll-off.
            tone=mix(vec3(.83,.8,.81),vec3(1.13,1.08,1.02),smoothstep(-.6,.9,dot(N,normalize(vec3(-.2,.5,1.)))));
          }else if(lighting==2){
            float side=dot(N,normalize(vec3(.91,.79,.24)));
            tone=mix(vec3(.42,.5,.66),vec3(1.42,1.19,.94),smoothstep(-.56,.76,side));
          }else if(lighting==3){
            tone=mix(vec3(.48,.49,.63),vec3(1.06,1.,.96),smoothstep(.095,.13,light));
          }else if(lighting==4){
            tone=mix(vec3(.47,.48,.68),vec3(.93,.97,1.14),smoothstep(-.54,.84,light));
          }
          color.rgb*=${skin ? 'lighting==0?vec3(1.):mix(vec3(1.),tone,.46)' : 'tone'};
          if(lighting==4)color.rgb+=vec3(.38,.52,.82)*rim*(.64+.36*N.y);
          ${eyes ? 'vec4 h=texture2D(highlight,baseUV); color.rgb=mix(color.rgb,h.rgb,h.a);' : ''}
          ${hair ? 'vec4 h=texture2D(highlight,detailUV); color.rgb+=h.rgb*h.a*.22;' : ''}
        }
        gl_FragColor=color;
        #include <colorspace_fragment>
      }`
  });
}

export function createViewer() {
  const scene = new T.Scene();
  const renderer = new T.WebGLRenderer({antialias:true,alpha:true});
  el('stage').append(renderer.domElement);
  const drawGrid=referenceGrid(el('stage'));
  const camera = new T.OrthographicCamera(-1,1,1,-1,.01,30);
  const orbit=modelOrbit(camera,renderer.domElement,draw);
  const {controls}=orbit;
  const atelierA=()=>document.body.dataset.edit==='a';
  let closeup=false;
  const loader = new T.TextureLoader();
  let size=new T.Vector3(1.33,1.6,0),center=new T.Vector3(0,.8,0),current;
  const composition=document.body.classList.contains('salon')?
    salonCamera(camera,orbit,draw,center,size,el('stage'),matchMedia('(prefers-reduced-motion: reduce)')):null;
  function dispose(group){
    if(!group) return;
    for(const mesh of group.children){
      mesh.geometry.dispose();
      mesh.material.forEach(mat=>mat.dispose());
    }
    Object.values(group.userData.textures).forEach(tex=>tex.dispose());
    scene.remove(group);
  }
  async function prepareModel(data){
  const group=new T.Group();
  const textures = group.userData.textures = {};
  try {
  await Promise.all(Object.entries(data.textures).map(async ([name,url])=>{
    const blob=url instanceof Blob;
    const src=blob?URL.createObjectURL(url):url;
    const tex=await loader.loadAsync(src).finally(()=>{if(blob)URL.revokeObjectURL(src);});
    tex.colorSpace = T.SRGBColorSpace;
    tex.wrapS=tex.wrapT=T.RepeatWrapping;
    tex.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
    textures[name]=tex;
  }));
  for(const p of data.parts){
    const geo = new T.BufferGeometry();
    for(const [name,src,size] of [['position',p.position,3],['normal',p.normal,3],['uv',p.uv,2],['detail',p.uv1,2]]){
      if(src) geo.setAttribute(name,new T.BufferAttribute(decode(src),size));
    }
    geo.setIndex(new T.BufferAttribute(decode(p.indices,Uint16Array),1));
    if(!p.normal) geo.computeVertexNormals();
    let offset=0;
    const materials=p.groups.map((g,i)=>{
      geo.addGroup(offset,g.count,i);
      offset+=g.count;
      return makeMaterial(g,textures);
    });
    const mesh=new T.Mesh(geo,materials);
    mesh.name=p.name;
    group.add(mesh);
  }
  return group;
  } catch(error){dispose(group);throw error;}
  }
  // A separate scene keeps both proofs independent of the user's camera,
  // hidden parts and the currently displayed hairstyle.
  async function hairProofs(data,angles=[0,90,180,-90]){
    const pair=await Promise.allSettled(data.map(prepareModel));
    const pixels=angles.length===1?256:480;
    const previous=renderer.getSize(new T.Vector2());
    const ratio=renderer.getPixelRatio();
    try{
      const failed=pair.find(r=>r.status==='rejected');
      if(failed)throw failed.reason;
      const box=new T.Box3();
      for(const {value} of pair)box.expandByObject(value);
      const height=box.max.y-box.min.y;
      const radius=height*.124,cy=box.max.y-radius*.87;
      const cam=new T.OrthographicCamera(-radius,radius,radius,-radius,.01,30);
      const proof=new T.Scene();
      renderer.setPixelRatio(1);
      renderer.setSize(pixels,pixels,false);
      return pair.map(({value})=>{
        proof.add(value);
        const result=angles.map(deg=>{
          const angle=deg*Math.PI/180;
          cam.position.set(4*Math.sin(angle),cy,4*Math.cos(angle));
          cam.lookAt(0,cy,0);
          renderer.render(proof,cam);
          return renderer.domElement.toDataURL('image/png');
        });
        proof.remove(value);
        return result;
      });
    }finally{
      for(const r of pair)if(r.status==='fulfilled')dispose(r.value);
      renderer.setPixelRatio(ratio);
      renderer.setSize(previous.x,previous.y,false);
      draw();
    }
  }
  async function show(data, valid=()=>true, reset=true, covered=null){
  const group=await prepareModel(data);
  if(covered)await covered;
  if(!valid()){dispose(group);return;}
  dispose(current);
  current=group;
  group.userData.glb=data.glb;
  scene.add(group);
  const bounds=new T.Box3().setFromObject(group);
  bounds.getCenter(center);
  bounds.getSize(size);
  composition?.setModel(group);
  resize();
  if(reset&&!composition?.composing) fit();
  el('stage').dispatchEvent(new CustomEvent('model-ready',{detail:{group,draw}}));
  }
  const views=[...document.querySelectorAll('[data-view]')];
  const pairs=el('viewPairs');
  function draw(){
    if(composition?.constrain()&&!el('stage').classList.contains('grid')){
      el('stage').classList.add('grid');
      el('grid').setAttribute('aria-pressed','true');
    }
    const frame=closeup?'head':'body';
    if(pairs&&pairs.dataset.frame!==frame)pairs.dataset.frame=frame;
    const dir=camera.position.clone().sub(controls.target).normalize();
    for(const button of views){
      const a=Number(button.dataset.view)*Math.PI/180;
      const active=dir.dot(new T.Vector3(Math.sin(a),0,Math.cos(a)))>.999999;
      button.setAttribute('aria-pressed',String(active&&(!button.dataset.frame||closeup===(button.dataset.frame==='head'))));
    }
    el('zoom').textContent=Math.round(camera.zoom*100)+'%';
    renderer.render(scene,camera);
    drawGrid(camera,renderer.getPixelRatio());
  }
  function clearGrid(){
    el('stage').classList.remove('grid');
    el('grid').setAttribute('aria-pressed','false');
  }
  function spin(){
    if(!current||!composition||composition.composing)return;
    closeup=false;
    clearGrid();
    composition.spin();
  }
  function orient(deg,frame,smooth=false){
    if(!frame)return orbit.orient(deg);
    closeup=frame==='head';
    const y=closeup?center.y+size.y*.35:center.y,z=closeup?headZoom():1;
    if(composition&&smooth){
      clearGrid();
      composition.frame(deg,y,z);
    }else orbit.orient(deg,y,z);
  }
  function headZoom(){
    if(composition)return composition.headZoom;
    return T.MathUtils.clamp(Math.min(camera.top*2/(size.y*.34),(camera.right-camera.left)/.52),1,controls.maxZoom);
  }
  function fit(){
    orient(0,'body');
  }
  function resize(){
    orbit.setPinned(atelierA());
    const wide=atelierA()&&innerWidth>800, stage=el('stage');
    const w=stage.clientWidth,available=stage.parentElement.clientHeight;
    const gallery=!!composition||wide&&w>=1120&&available>=595&&w/available>=1.39;
    document.body.classList.toggle('gallery',gallery);
    const h=composition?available:stage.clientHeight;
    if(w<1 || h<1)return;
    renderer.setPixelRatio(Math.min(devicePixelRatio,2));
    renderer.setSize(w,stage.clientHeight);
    if(composition){
      const style=getComputedStyle(stage.parentElement);
      const {format,sheet,panorama}=document.body.dataset;
      const original=!format||format==='desktop'&&panorama===undefined;
      // The panel slides in with a transform. Measure its final edge, not an animation frame.
      const cover=sheet==='full'?1:original?undefined:(el('album').offsetWidth-stage.getBoundingClientRect().left)/w;
      composition.resize({closeup,cover,
        fitWidth:Number(style.getPropertyValue('--fit-width'))||undefined,
        fitHeight:Number(style.getPropertyValue('--fit-height'))||undefined});
      draw();
      return;
    }
    const cabinet=document.body.matches('.console,.studio');
    const scale=Math.min(Math.max(80,h-(cabinet?Math.min(104,h*.17):192))/size.y,
                         Math.max(80,w*(gallery ? .45 : wide ? .67 : 1)-(w>600&&!cabinet?130:42))/size.x);
    // Align the optical axis with the arch while retaining the full pan area.
    camera.left=-(camera.right=w/scale/2);
    camera.bottom=-(camera.top=h/scale/2);
    if(wide&&!gallery)camera.setViewOffset(w,h,-.055*w,0,w,h);
    else camera.clearViewOffset();
    draw();
  }
  function zoom(k){
    camera.zoom=T.MathUtils.clamp(k,controls.minZoom,controls.maxZoom);
    camera.updateProjectionMatrix();
    draw();
  }
  function toggle(id,action){
    const b=el(id);
    b.onclick=()=>{
      const enabled=b.getAttribute('aria-pressed')!=='true';
      b.setAttribute('aria-pressed',String(enabled));
      action(enabled);
      draw();
    };
  }
  views.forEach(button=>button.onclick=()=>orient(Number(button.dataset.view),button.dataset.frame,true));
  el('head').onclick=()=>{
    const direction=camera.position.clone().sub(controls.target);
    controls.target.set(0,1.417,0);
    camera.position.copy(controls.target).add(direction);
    controls.update();
    zoom(Math.min(camera.top*2/.51,camera.right*2/.45));
  };
  el('fit').onclick=el('reset').onclick=fit;
  el('plus').onclick=()=>zoom(camera.zoom*1.25);
  el('minus').onclick=()=>zoom(camera.zoom/1.25);
  function updateLight(){
    draw();
    if(composition)el('stage').dispatchEvent(new Event('lighting-changed'));
  }
  function setLight(i){
    lighting.value=i<0?0:i;
    flat.value=i<0;
    updateLight();
  }
  toggle('shade',v=>{
    flat.value=!v;
    if(composition)el('stage').dispatchEvent(new Event('lighting-changed'));
  });
  toggle('grid',v=>el('stage').classList.toggle('grid',v));
  window.addEventListener('resize',resize);
  window.addEventListener('hashchange',resize);
  const observer=new ResizeObserver(resize);
  observer.observe(el('stage'));
  if(composition)observer.observe(el('stage').parentElement);
  resize();
  fit();
  if(composition){
    const reset=document.createElement('button');
    reset.id='zoom';reset.title='缩放至 100%';
    reset.setAttribute('aria-label',reset.title);
    reset.textContent=el('zoom').textContent;
    el('zoom').replaceWith(reset);
    reset.onclick=()=>{closeup=false;composition.resetScale();};
  }
  return {show,scene,renderer,draw,composition,setLight,hairProofs,spin};
}
if(el('model')) Promise.resolve().then(()=>createViewer().show(JSON.parse(el('model').textContent))).then(()=>{
  el('status').hidden=true;
}).catch(e=>{
  el('status').textContent='显示失败，请使用支持 WebGL 2 的浏览器。'+e.message;
  console.error(e);
});
