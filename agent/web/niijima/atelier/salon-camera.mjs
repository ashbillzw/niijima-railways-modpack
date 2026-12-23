import {Vector3,Quaternion,Matrix4} from 'three';

// Interpolate camera direction and target separately to orbit at a constant distance.
// The off-axis projection keeps the composition fixed during wheel zoom.
export function salonCamera(camera,orbit,draw,center,size,stage,reduced){
  const {controls}=orbit;
  let restore=null,raf=0,shift=0,opened=false,destination=null;
  let albumShift=.184,headZoom=1,span=0;
  const snapshot=()=>({rotation:camera.quaternion.clone(),target:controls.target.clone(),zoom:camera.zoom,shift});
  function project(){
    const w=stage.clientWidth,h=stage.parentElement?.clientHeight||stage.clientHeight;
    const extra=stage.clientHeight-h;
    if(shift||extra)camera.setViewOffset(w,h,-shift*w,-extra,w,h+extra);
    else camera.clearViewOffset();
  }
  const direction=new Vector3(.54,.13,1).normalize();
  const facing=new Quaternion().setFromRotationMatrix(new Matrix4().lookAt(direction,new Vector3(),camera.up));
  const up=new Vector3(0,1,0).applyQuaternion(facing);
  const sample=new Vector3(),offset=new Vector3(),inverse=new Quaternion();
  let group,topEdge,travelling=false,pan=false;
  const excess=(v,limit)=>v-Math.max(-limit,Math.min(limit,v));
  function setModel(model){
    group=model;
    // One scan per costume. Also reserve the full turning radius on narrow stages.
    topEdge=-Infinity;
    let radiusSq=0;
    for(const mesh of group.children){
      const points=mesh.geometry.attributes.position;
      for(let i=0;i<points.count;i++){
        sample.fromBufferAttribute(points,i);
        topEdge=Math.max(topEdge,sample.dot(up));
        radiusSq=Math.max(radiusSq,sample.x*sample.x+sample.z*sample.z);
      }
    }
    span=2*Math.sqrt(radiusSq);
  }
  // Main is the visible composition. Any extra canvas above it sits under the wordmark.
  // The desktop has its own original crop. Elsewhere cover is the fraction behind the album.
  function resize({fitWidth=.442,fitHeight=.84,cover,closeup=false}={}){
    const w=stage.clientWidth,h=stage.parentElement.clientHeight;
    const width=cover===undefined?size.x:Math.max(size.x,span);
    const scale=Math.min(h*fitHeight/size.y,w*fitWidth/width);
    const oldTop=camera.top,oldHead=headZoom,wasFull=albumShift===null;
    camera.left=-(camera.right=w/scale/2);
    camera.bottom=-(camera.top=h/scale/2);
    headZoom=Math.min(controls.maxZoom,Math.max(1,Math.min(2*camera.top/(size.y*.34),2*camera.right/.52)));
    albumShift=cover===undefined ? .184 : cover>=1 ? null : Math.max(0,cover/2);

    // Keep any user zoom relative to the active preset, including the saved pre-album view.
    if(closeup&&headZoom!==oldHead){
      const view=restore||camera;
      view.zoom=Math.max(controls.minZoom,Math.min(controls.maxZoom,view.zoom*headZoom/oldHead));
      if(!restore&&travelling)destination.zoom=headZoom;
    }
    if(opened){
      const fill=wasFull||travelling?1.41:camera.zoom*size.y/(2*oldTop);
      const view=albumShift===null?restore:pose(fill);
      if(travelling)Object.assign(destination,view);
      else{
        camera.zoom=view.zoom;
        shift=view.shift;
        orbit.place(view.rotation,view.target);
        controls.enabled=albumShift!==null;
      }
    }
    project();
  }
  function pose(fill=1.41){
    const height=size.y/fill;
    const y=((topEdge??center.y+size.y/2)-.42*height)/up.y;
    return {rotation:facing,target:new Vector3(0,y,0),zoom:camera.top*2/height,shift:albumShift};
  }
  controls.domElement.addEventListener('pointermove',e=>{pan=e.buttons===1;},true);
  controls.addEventListener('end',()=>{pan=false;});
  function constrain(){
    if(travelling)return false;
    if(opened){
      if(albumShift===null)return false;
      const fill=camera.zoom*size.y/(2*camera.top);
      const view=pose(Math.max(.86,Math.min(3.8,fill)));
      camera.zoom=view.zoom;
      camera.updateProjectionMatrix();
      orbit.place(view.rotation,view.target);
      return false;
    }
    if(!group)return false;
    const w=2*camera.right/camera.zoom,h=2*camera.top/camera.zoom;
    inverse.copy(camera.quaternion).invert();
    offset.copy(controls.target).sub(center).applyQuaternion(inverse);
    // Keep the torso between the mounts at normal scale. At high zoom the
    // edges (hands, hem, etc.) must still be reachable.
    const slack=Math.max(0,1-1/camera.zoom);
    const limitX=.205*w+slack*size.x/2,limitY=.43*h+slack*size.y/2;
    offset.set(-excess(offset.x,limitX),-excess(offset.y,limitY),0).applyQuaternion(camera.quaternion);
    controls.target.add(offset);
    camera.position.add(offset);
    // A box alone has empty corners, especially around the arms of a T-pose.
    // Stop scanning as soon as any visible vertex is in the safe rectangle.
    let best=Infinity;
    scan:for(const mesh of group.children){
      if(!mesh.visible)continue;
      const points=mesh.geometry.attributes.position;
      for(let i=0;i<points.count;i++){
        sample.fromBufferAttribute(points,i).sub(controls.target).applyQuaternion(inverse);
        const x=excess(sample.x,.215*w),y=excess(sample.y,.36*h);
        const dist=x*x+y*y;
        if(dist<best){best=dist;offset.set(x,y,0);}
        if(!dist)break scan;
      }
    }
    if(best>0&&best<Infinity){
      offset.applyQuaternion(camera.quaternion);
      controls.target.add(offset);
      camera.position.add(offset);
    }
    offset.copy(controls.target).sub(orbit.pivot).applyQuaternion(inverse);
    const side=offset.x/w;
    const clear=side>.14?'left':side<-.14?'right':'';
    if(stage.dataset.clear!==clear)stage.dataset.clear=clear;
    return pan&&(!!clear||Math.abs(offset.y)>.18*h);
  }
  function transition(open){
    if(opened===open)return;
    opened=open;
    if(!restore)restore=snapshot();
    // A full sheet has no visible model beside it. Keep the user's camera in place.
    fly(open&&albumShift!==null?pose():restore,albumShift===null?0:820);
  }
  // The approach and the turn share one RAF. Interrupting either leaves the
  // current camera transform intact for the incoming OrbitControls gesture.
  let rate=0;
  function spin(){
    if(restore||!group)return;
    if(rate){rate+=Math.PI/12;return;}
    rate=Math.PI/6;
    const axis=new Vector3(0,1,0),rotation=new Quaternion();
    let angle=0,last;
    function tick(now){
      const dt=Math.max(0,Math.min(100,now-last))/1000;
      last=now;
      angle=(angle+dt*rate)%(2*Math.PI);
      orbit.place(rotation.setFromAxisAngle(axis,angle),center);
      draw();
      raf=requestAnimationFrame(tick);
    }
    frame(0,center.y,1,()=>{
      last=performance.now();
      raf=requestAnimationFrame(tick);
    });
  }
  function stopSpin(){
    if(!rate)return;
    rate=0;
    cancelAnimationFrame(raf);
    raf=0;
    travelling=false;
    destination=null;
    controls.enabled=controls.enablePan=controls.enableRotate=controls.zoomToCursor=true;
  }
  function frame(degrees,y,zoom,arrived){
    if(restore)return;
    const rotation=new Quaternion().setFromAxisAngle(new Vector3(0,1,0),degrees*Math.PI/180);
    const target=new Vector3(0,y,0);
    orbit.pivot.copy(target);
    fly({rotation,target,zoom,shift:0},480,arrived);
  }
  function fly(to,ms,arrived){
    travelling=true;
    destination=to;
    pan=false;
    cancelAnimationFrame(raf);
    const from=snapshot();
    controls.enablePan=controls.enableRotate=controls.zoomToCursor=false;
    controls.enabled=false;
    const start=performance.now(),duration=reduced.matches?0:ms;
    const rotation=new Quaternion(),target=new Vector3();
    function step(now){
      const t=duration?Math.min(1,Math.max(0,(now-start)/duration)):1;
      const k=t*t*t*(10+t*(-15+6*t));
      rotation.slerpQuaternions(from.rotation,to.rotation,k);
      target.lerpVectors(from.target,to.target,k);
      camera.zoom=t===1?to.zoom:from.zoom*Math.pow(to.zoom/from.zoom,k);
      shift=from.shift+(to.shift-from.shift)*k;
      project();
      orbit.place(rotation,target);
      travelling=t<1;
      draw();
      if(t<1){raf=requestAnimationFrame(step);return;}
      raf=0;
      destination=null;
      controls.enabled=!opened||albumShift!==null;
      if(!opened){
        restore=null;
        controls.enablePan=controls.enableRotate=controls.zoomToCursor=true;
      }
      arrived?.();
    }
    step(start);
  }
  function resetScale(){
    if(restore)return;
    orbit.pivot.copy(center);
    fly({...snapshot(),zoom:1,target:center.clone()},340);
  }
  return {spin,stopSpin,transition,frame,resetScale,project,resize,setModel,constrain,
    get headZoom(){return headZoom;},get composing(){return !!restore;}};
}
