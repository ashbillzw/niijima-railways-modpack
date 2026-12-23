import assert from 'node:assert/strict';
import {OrthographicCamera,Vector3,Float32BufferAttribute} from 'three';
import {modelOrbit} from './model-orbit.mjs';
import {salonCamera} from './salon-camera.mjs';

// Drive the installed OrbitControls with a minimal offscreen event target.
const canvas=Object.assign(new EventTarget(),{
  clientWidth:1200,clientHeight:800,style:{},getRootNode(){return this;},
  setPointerCapture(){},releasePointerCapture(){},
  getBoundingClientRect(){return {left:0,top:0,width:this.clientWidth,height:this.clientHeight};}
});
const camera=new OrthographicCamera(-1.5,1.5,1,-1,.01,30);
const orbit=modelOrbit(camera,canvas,()=>camera.updateMatrixWorld());
orbit.setPinned(true);
function drag(button,x,y){
  for(const [type,k] of [['pointerdown',0],['pointermove',.5],['pointermove',1],['pointerup',1]]){
    canvas.dispatchEvent(Object.assign(new Event(type),{
      button,pointerId:1,pointerType:'mouse',clientX:600+x*k,clientY:400+y*k
    }));
  }
}
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,a+' != '+b);
for(const shift of [0,.055]){
  camera.setViewOffset(1200,800,-1200*shift,0,1200,800);
  for(const degree of [0,90,180,-90])for(const head of [false,true]){
    const y=head?1.39:.8;
    const projected=()=>new Vector3(0,y,0).project(camera);
    orbit.orient(degree,y,head?3.6:1);
    near(projected().x,shift*2);
    near(projected().y,0);
    const initial=camera.quaternion.clone();
    drag(0,120,44);
    near(projected().x,.2+shift*2);
    near(projected().y,-.11);
    near(initial.angleTo(camera.quaternion),0);
    canvas.dispatchEvent(Object.assign(new Event('wheel'),{clientX:321,clientY:262,deltaY:-90,deltaMode:0}));
    const before=projected();
    for(const [x,z] of [[175,0],[-90,65],[580,-164]]){
      drag(2,x,z);
      near(projected().x,before.x);
      near(projected().y,before.y);
    }
    assert.ok(initial.angleTo(camera.quaternion)>.1);
  }
}
console.log('All eight camera presets passed pan, cursor zoom and pivot checks in both layouts.');

// A costume whose sleeves are widest between the front and side presets.
const center=new Vector3(0,.8,0),size=new Vector3(1.26,1.6,.68);
const points=new Float32BufferAttribute([0,0,0,0,1.6,0,-.63,1.1,-.34,.63,1.1,.34],3);
const salon=salonCamera(camera,orbit,()=>camera.updateMatrixWorld(),center,size,canvas,{matches:true});
salon.setModel({children:[{visible:true,geometry:{attributes:{position:points}}}]});
globalThis.cancelAnimationFrame=()=>{};
function place(w,h,fitWidth,fitHeight,cover,closeup=false){
  canvas.clientWidth=w;
  canvas.clientHeight=h+48;
  canvas.parentElement={clientHeight:h};
  salon.resize({fitWidth,fitHeight,cover,closeup});
}
place(1123,752);
near(camera.top,752/2/Math.min(752*.84/size.y,1123*.442/size.x));
for(const layout of [[615,335,.52,.86,.31],[768,645,.52,.86,.5],[390,477,.9,.88,1]]){
  place(...layout);
  const [,h,fitWidth,fitHeight]=layout;
  for(let angle=0;angle<360;angle+=15){
    orbit.orient(angle,.8,1);
    for(let i=0;i<points.count;i++){
      const p=new Vector3().fromBufferAttribute(points,i).project(camera);
      const y=(1-p.y)*canvas.clientHeight/2-48;
      assert.ok(Math.abs(p.x)<=fitWidth+1e-6);
      assert.ok(Math.abs(y-h/2)<=h*fitHeight/2+1e-4);
    }
  }
}

// Switch from a full sheet to a half sheet while inspecting the side of the head.
orbit.orient(90,1.36,salon.headZoom*1.2);
const before=camera.position.clone(),pivot=orbit.pivot.clone();
salon.transition(true);
assert.equal(orbit.controls.enabled,false);
near(camera.position.distanceTo(before),0);
place(768,645,.52,.86,.5,true);
near(orbit.controls.target.clone().project(camera).x,.5);
place(615,335,.52,.86,.31,true);
near(orbit.controls.target.clone().project(camera).x,.31);
salon.transition(false);
near(camera.zoom,salon.headZoom*1.2);
near(camera.position.distanceTo(before),0);
assert.ok(orbit.controls.enabled&&orbit.pivot.equals(pivot));

// Pinch with two pointers, lift one and rotate with the remaining finger.
function touch(type,id,x){
  canvas.dispatchEvent(Object.assign(new Event('pointer'+type),{
    pointerType:'touch',pointerId:id,pageX:x,pageY:150,clientX:x,clientY:150
  }));
}
const initial=camera.zoom;
touch('down',1,200);touch('down',2,300);
touch('move',2,340);touch('up',2,340);
assert.ok(camera.zoom>initial);
const projected=pivot.clone().project(camera),rotation=camera.quaternion.clone();
touch('move',1,240);touch('up',1,240);
assert.ok(rotation.angleTo(camera.quaternion)>.1);
near(pivot.clone().project(camera).x,projected.x);
near(pivot.clone().project(camera).y,projected.y);
console.log('Responsive camera fit, album restore, pinch and touch rotation passed.');
