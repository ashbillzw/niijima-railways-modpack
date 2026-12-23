import {MOUSE,Vector3,Quaternion} from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';

export function modelOrbit(camera,canvas,draw){
  const controls=new OrbitControls(camera,canvas);
  controls.enableDamping=false;
  controls.zoomToCursor=true;
  controls.minZoom=.32;
  controls.maxZoom=40;
  controls.rotateSpeed=.78;
  controls.zoomSpeed=1.25;
  const pivot=new Vector3(),lastRotation=camera.quaternion.clone();
  const delta=new Quaternion(),offset=new Vector3();
  let pinned=false;
  function setPinned(on){
    pinned=on;
    controls.mouseButtons.LEFT=on?MOUSE.PAN:MOUSE.ROTATE;
    controls.mouseButtons.RIGHT=on?MOUSE.ROTATE:MOUSE.PAN;
  }
  // Rotate the pan displacement with the camera. The model pivot keeps
  // its projected position even when OrbitControls has moved its target.
  controls.addEventListener('change',()=>{
    if(pinned&&1-Math.abs(lastRotation.dot(camera.quaternion))>1e-12){
      delta.copy(lastRotation).invert().premultiply(camera.quaternion);
      offset.copy(controls.target).sub(pivot).applyQuaternion(delta).add(pivot).sub(controls.target);
      controls.target.add(offset);
      camera.position.add(offset);
    }
    lastRotation.copy(camera.quaternion);
    draw();
  });
  function orient(deg,focusY,zoom){
    if(focusY!==undefined){
      pivot.set(0,focusY,0);
      controls.target.copy(pivot);
      camera.zoom=zoom;
      camera.updateProjectionMatrix();
    }
    const a=deg*Math.PI/180;
    camera.position.set(4*Math.sin(a),0,4*Math.cos(a)).add(controls.target);
    camera.lookAt(controls.target);
    lastRotation.copy(camera.quaternion);
    controls.update();
    draw();
  }
  function place(rotation,target){
    controls.target.copy(target);
    camera.position.set(0,0,4).applyQuaternion(rotation).add(target);
    camera.quaternion.copy(rotation);
    lastRotation.copy(rotation);
    camera.updateMatrixWorld();
  }
  return {controls,pivot,setPinned,orient,place};
}
