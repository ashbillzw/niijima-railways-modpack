const selectDemo=(scene)=>loadScene(scene,true);
document.addEventListener('visibilitychange',()=>{
 if(!job?.speech)return;
 if(document.hidden)job.pausedAt=performance.now();
 else if(job.pausedAt!==undefined){
   job.start+=performance.now()-job.pausedAt;
   delete job.pausedAt;
 }
});
