import assert from 'node:assert/strict';
import {OrthographicCamera,Vector3} from 'three';
import {modelOrbit} from './model-orbit.mjs';

// Drive the installed OrbitControls with a minimal offscreen event target.
const canvas=Object.assign(new EventTarget(),{
  clientWidth:1200,clientHeight:800,style:{},getRootNode(){return this;},
  setPointerCapture(){},releasePointerCapture(){},
  getBoundingClientRect(){return {left:0,top:0,width:1200,height:800};}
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
