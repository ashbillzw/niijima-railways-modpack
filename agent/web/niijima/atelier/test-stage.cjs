const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {stage}=require('./stage-site.cjs');

const temp=fs.mkdtempDisposableSync(path.join(os.tmpdir(),'atelier-stage-'));
try{
  const site=path.join(temp.path,'site'),build=path.join(temp.path,'build'),out=path.join(temp.path,'out');
  function put(root,name,bytes){
    const file=path.join(root,name);
    fs.mkdirSync(path.dirname(file),{recursive:true});
    fs.writeFileSync(file,bytes);
  }
  function bundle(root,text){
    const name='atelier-'+createHash('sha256').update(text).digest('hex').slice(0,12)+'.js';
    put(root,name,text);
    put(root,'index.html','<html data-assets="1080365"><script src="'+name+'"></script></html>');
    return name;
  }
  const old=bundle(site,'old'),prev=bundle(site,'previous'),next=bundle(build,'new');
  const catalog=JSON.stringify({idols:[{id:'014mir',outfits:[{id:'014mir-ss201'}]}]});
  put(site,'1080365/catalog.json',catalog);
  for(const name of ['1080365/model/a.glb','1080365/thumb/a.png','archive/private.zip','index.before','extra.js'])
    put(site,name,'excluded');
  put(temp.path,'archive/secret','private');
  put(build,'licenses/unrelated.txt','excluded');
  const licenses=['OFL.txt','notoserifjp-OFL.txt','notoserifsc-OFL.txt','sourceserif4-OFL.txt','three.txt'];
  for(const name of licenses)put(build,'licenses/'+name,name);

  const result=stage(site,out,build);
  assert.equal(result.previous,prev);
  assert.equal(result.next,next);
  assert.deepEqual(fs.readdirSync(out).sort(),[old,prev,next,'index.html','licenses','1080365'].sort());
  assert.deepEqual(fs.readdirSync(path.join(out,'licenses')).sort(),licenses.sort());
  assert.deepEqual(fs.readdirSync(path.join(out,'1080365')),['catalog.json']);
  assert.equal(fs.readFileSync(path.join(out,'1080365/catalog.json'),'utf8'),catalog);
  assert.throws(()=>stage(site,out,build),{code:'EEXIST'});
  assert.throws(()=>stage(site,path.join(site,'new'),build),/separate/);
  assert.throws(()=>stage(path.join(temp.path,'archive'),out,build),/public/);
  put(site,prev,'modified');
  assert.throws(()=>stage(site,out,build),/hash mismatch/);
  console.log('Atelier staging passed: current and old scripts, licenses and catalog only, no overwrite.');
}finally{temp.remove();}
