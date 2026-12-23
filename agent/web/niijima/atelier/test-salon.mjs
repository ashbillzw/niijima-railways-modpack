import {category,groups,albumSearch,eyePosition} from './album.mjs';
import assert from 'node:assert/strict';
import {OrthographicCamera,Vector3,Quaternion,Float32BufferAttribute} from 'three';
import {modelOrbit} from './model-orbit.mjs';
import {salonCamera} from './salon-camera.mjs';
import {wardrobeChoice} from './salon-choice.mjs';
import {studioLayout} from './layout.mjs';

// The album uses the available width independently of the position of the reels.
for(const [w,h,format,sheet,panorama=false] of [
  [280,650,'pocket','full'],[390,844,'pocket','full'],[459,320,'pocket','full'],
  [460,320,'compact','full'],[844,390,'compact','full'],[819,600,'compact','full'],
  [820,489,'compact','full'],[820,490,'compact','split'],[1024,768,'compact','split'],
  [649,880,'pocket','full'],[650,880,'book','full'],[768,1024,'book','full'],
  [1024,1024,'book','split'],[1180,820,'compact','split'],
  [1100,639,'compact','split'],[1100,640,'desktop','split'],[1440,810,'desktop','split'],
  [2120,1000,'desktop','split'],[2121,1000,'desktop','split',true],[3840,1080,'desktop','split',true]
]){
  assert.deepEqual(studioLayout(w,h),{format,sheet,panorama},w+' × '+h);
}

const choice=wardrobeChoice();
const normal={outfits:[{code:'ss001'},{code:'ss201'},{code:'ss101'}]};
const extra={outfits:[{code:'pr001'}]};
for(const code of ['ss201','ss101']){
  if(code==='ss101')choice.select(normal.outfits[2]);
  assert.equal(choice.match(extra).code,'pr001');
  assert.equal(choice.match(normal).code,code);
}
const canvas=Object.assign(new EventTarget(),{
  style:{},dataset:{},getRootNode(){return this;},clientWidth:998,clientHeight:668
});
const camera=new OrthographicCamera(-1.5,1.5,1,-1,.01,30);
const draw=()=>camera.updateMatrixWorld();
const orbit=modelOrbit(camera,canvas,draw);
const {controls}=orbit;
const center=new Vector3(0,.8,0),size=new Vector3(1.3,1.6,.5);
const salon=salonCamera(camera,orbit,draw,center,size,canvas,{matches:false});
let callback;
globalThis.requestAnimationFrame=f=>{callback=f;return 1;};
globalThis.cancelAnimationFrame=()=>{callback=null;};
orbit.orient(-90,1.4,3.7);
controls.target.x+=.19;camera.position.x+=.19;
const original=camera.position.clone(),q=camera.quaternion.clone();
salon.transition(true);
callback(performance.now()+310);
assert.ok(camera.position.distanceTo(original)>.05);
callback(performance.now()+1000);
assert.equal(controls.enableRotate,false);
assert.equal(controls.enablePan,false);
assert.ok(controls.enabled&&controls.enableZoom&&!controls.zoomToCursor);
const aim=controls.target.clone().project(camera);
assert.ok(Math.abs(aim.x-.368)<1e-6);
assert.ok(camera.position.x>controls.target.x&&camera.position.y>controls.target.y);
camera.zoom=2.8;
salon.transition(false);
callback(performance.now()+1000);
assert.ok(controls.enablePan&&controls.enableRotate&&controls.zoomToCursor);
assert.ok(original.distanceTo(camera.position)<1e-6&&q.angleTo(camera.quaternion)<1e-6);
assert.ok(Math.abs(camera.zoom-3.7)<1e-6);
salon.transition(true);
callback(performance.now()+310);
salon.transition(false);
callback(performance.now()+1000);
assert.ok(original.distanceTo(camera.position)<1e-6&&!salon.composing);

// Orthographic album zoom keeps the highest point 8% from the top.
const points=new Float32BufferAttribute([0,0,0,0,.8,0,0,1.6,0,.64,1.25,0,-.64,1.25,0],3);
salon.setModel({children:[{visible:true,geometry:{attributes:{position:points}}}]});
orbit.orient(0,.8,1);
salon.transition(true);
callback(performance.now()+1000);
for(const zoom of [.15,1.5,2.6,40]){
  camera.zoom=zoom;
  salon.constrain();
  const crown=new Vector3(0,1.6,0).project(camera);
  assert.ok(Math.abs(crown.y-.84)<1e-6);
  if(zoom<1)assert.ok(new Vector3().project(camera).y>-.99);
  if(zoom===40)assert.ok(Math.abs(new Vector3(0,1.42,0).project(camera).y)<.2);
}
salon.transition(false);
callback(performance.now()+1000);
const gesture=new Event('pointermove');
gesture.buttons=1;
canvas.dispatchEvent(gesture);
for(const zoom of [1,4,40])for(const sign of [-1,1]){
  camera.zoom=zoom;
  camera.updateProjectionMatrix();
  orbit.place(camera.quaternion,new Vector3(sign*10,8,0));
  assert.ok(salon.constrain());
  camera.updateMatrixWorld();
  const visible=Array.from({length:points.count},(_,i)=>new Vector3().fromBufferAttribute(points,i).project(camera));
  assert.ok(visible.some(p=>Math.abs(p.x)<.44&&Math.abs(p.y)<.74));
}
controls.dispatchEvent({type:'end'});
assert.equal(salon.constrain(),false);
orbit.orient(0,.8,1);
assert.equal(salon.constrain(),false);
assert.equal(canvas.dataset.clear,'');

salon.frame(180,1.4,3.7);
callback(performance.now()+220);
assert.ok(!controls.enabled&&camera.zoom>1&&camera.zoom<3.7);
const midway=camera.position.clone();
salon.frame(90,.8,1);
assert.ok(camera.position.distanceTo(midway)<1e-6);
callback(performance.now()+600);
assert.ok(controls.enabled&&controls.enablePan&&controls.enableRotate);
assert.ok(camera.position.distanceTo(new Vector3(4,.8,0))<1e-6);
assert.equal(orbit.pivot.y,.8);
// Extending the canvas above the stage should not move the optical center.
canvas.parentElement={clientHeight:668};
canvas.clientHeight=720;
salon.project();
assert.ok(Math.abs((1-center.clone().project(camera).y)*360-386)<1e-6);

const cast = [
  ["001har",1], ["002chi",2], ["003mik",3], ["004yuk",1], ["005yay",3], ["006mak",1], ["007ior",2],
  ["008tak",2], ["009rit",2], ["010azu",3], ["011ami",3], ["012mam",3], ["013hib",1], ["014mir",1],
  ["015siz",2], ["016tsu",3], ["017kth",1], ["018ele",3], ["019min",1], ["020meg",2], ["021mat",1],
  ["022ser",3], ["023aka",3], ["024ann",3], ["025roc",2], ["026yur",1], ["027say",1], ["028ari",1],
  ["029umi",1], ["030iku",1], ["031tom",2], ["032emi",1], ["033sih",2], ["034ayu",2], ["035hin",3],
  ["036kan",1], ["037nao",1], ["038chz",2], ["039kon",3], ["040tam",3], ["041fuk",3], ["042miy",3],
  ["043nor",1], ["044miz",2], ["045kar",3], ["046rio",2], ["047sub",2], ["048rei",3], ["049mom",2],
  ["050jul",2], ["051tmg",2], ["052kao",3], ["201xxx",5], ["202xxx",5], ["205xxx",5], ["204xxx",5]
].map(([id,type])=>({id,type,outfits:[]}));
assert.ok(cast.every(i=>eyePosition(i.id)?.length===2));
assert.deepEqual(groups.cast.map(g=>cast.filter(albumSearch(g)).length),[13,13,13,13,4]);
for(const kind of ['SSR','SR','其他','私服']){
  const o={kind,variant:1};
  assert.equal(category(o),kind);
  assert.ok(albumSearch(kind+' アナザー')(o));
  assert.equal(albumSearch('another')({...o,variant:0}),false);
}
for(const [i,key] of ['765PRO ALLSTARS','プリンセス','ふぇありー','ｴﾝｼﾞｪﾙ','Ex'].entries()){
  assert.deepEqual(cast.filter(albumSearch(key)),cast.filter(albumSearch(groups.cast[i])));
}
assert.ok(!albumSearch('sr')({kind:'SSR'}));
assert.ok(albumSearch('SSR アナザー2')({kind:'SSR',variant:2}));
assert.ok(albumSearch('Pr 未来')({id:'014mir',name:'春日未来',type:1,outfits:[]}));
for(const [code,expected] of [['gs001','Guest'],['gs101','Guest'],['ex089','周年'],['ex147','主题'],['ex047','主题'],['ex085','主题']]){
  const item={code,kind:'其他'};
  assert.equal(category(item),expected);
  assert.ok(albumSearch(code.slice(0,2))(item));
}
const guestLooks=['gs001','gs101','ex001'].map(code=>({code,kind:'其他'}));
assert.ok(groups.dress.includes('Guest'));
for(const term of ['GS','Guest','guest','ゲスト','嘉宾']){
  assert.deepEqual(guestLooks.filter(albumSearch(term)),guestLooks.slice(0,2));
}
assert.deepEqual(guestLooks.filter(albumSearch('Guest GS101')),[guestLooks[1]]);
assert.ok(albumSearch('PR001')({kind:'日常',code:'pr001'}));
assert.equal(category({kind:'日常'}),'私服');
salon.frame(90,1.4,3.7);
callback(performance.now()+650);
salon.resetScale();
callback(performance.now()+450);
assert.ok(Math.abs(camera.zoom-1)<1e-6&&controls.target.distanceTo(center)<1e-6);
assert.ok(camera.position.distanceTo(new Vector3(4,.8,0))<1e-6);
// Signature turns start at front full-body, even if the last view was a closeup.
salon.frame(90,1.4,3.7);
callback(performance.now()+650);
salon.spin();
callback(performance.now()+620);
assert.ok(controls.enabled&&camera.position.distanceTo(new Vector3(0,.8,4))<1e-6&&camera.zoom===1);
const time=performance.now();
callback(time+100);
const firstTurn=camera.quaternion.clone();
salon.spin();
callback(time+200);
assert.ok(camera.quaternion.angleTo(firstTurn)>firstTurn.angleTo(new Quaternion()));
const stopped=camera.position.clone();
salon.stopSpin();
assert.equal(callback,null);
assert.ok(stopped.equals(camera.position)&&controls.enabled);
salon.frame(-90,1.4,3.7);
callback(performance.now()+650);
salon.spin();
callback(performance.now()+180);
const approach=camera.position.clone(),partialZoom=camera.zoom;
salon.stopSpin();
assert.ok(controls.enabled&&controls.enablePan&&controls.enableRotate&&controls.zoomToCursor);
assert.ok(camera.position.equals(approach)&&camera.zoom===partialZoom);
salon.frame(180,.8,1);
callback(performance.now()+650);
assert.ok(camera.position.distanceTo(new Vector3(0,.8,-4))<1e-6);
console.log('Wardrobe fallback, camera lock, framing, restoration, pan limits, head zoom, signature spin and interruption passed.');
