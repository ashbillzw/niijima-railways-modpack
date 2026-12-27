/* Assemble the disk-resident files offline. Do not walk the NAS or follow links. */
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');

const version='1080365';
const script=/^atelier-([a-f0-9]{12})\.js$/;
function file(root,name){
  const src=path.join(root,name);
  if(!fs.lstatSync(src).isFile())throw Error('Expected a regular file: '+src);
  return fs.readFileSync(src);
}
function dir(root,name){
  const src=path.join(root,name);
  if(!fs.lstatSync(src).isDirectory())throw Error('Expected a directory: '+src);
  return src;
}
function referenced(html){
  const name=html.match(/<script\b[^>]*\bsrc="([^"]+)"/)?.[1];
  if(!script.test(name)||!html.includes('data-assets="'+version+'"'))throw Error('Unexpected Atelier entry');
  return name;
}
function stage(site,output,build=path.join(__dirname,'build')){
  if(!fs.lstatSync(site).isDirectory())throw Error('Use a local site/ directory, not a link');
  site=fs.realpathSync(site);
  if(path.basename(site)!=='site'||site.toLowerCase().split(path.sep).includes('archive'))
    throw Error('Use an offline copy of the public site/ only');
  const parent=fs.realpathSync(path.dirname(output));
  const inside=(root,p)=>p===root||p.startsWith(root+path.sep);
  if([site,__dirname,path.resolve(__dirname,'../dist')].some(root=>inside(root,parent))||
     parent.toLowerCase().split(path.sep).includes('archive'))throw Error('Use a separate staging folder');

  const html=file(build,'index.html');
  const next=referenced(html.toString());
  const previous=referenced(file(site,'index.html').toString());
  const catalog=file(dir(site,version),'catalog.json');
  const first=JSON.parse(catalog).idols?.find(i=>i.id==='014mir');
  if(!first?.outfits.some(o=>o.id==='014mir-ss201'))throw Error('Missing initial outfit in catalog');

  const files=new Map([[version+'/catalog.json',catalog]]);
  const licenses=dir(build,'licenses');
  for(const name of ['OFL.txt','notoserifjp-OFL.txt','notoserifsc-OFL.txt','sourceserif4-OFL.txt','three.txt'])
    files.set('licenses/'+name,file(licenses,name));

  function addScript(root,name){
    const bytes=file(root,name);
    const hash=createHash('sha256').update(bytes).digest('hex').slice(0,12);
    if(hash!==script.exec(name)[1])throw Error('Script hash mismatch: '+name);
    files.set(name,bytes);
  }
  for(const name of fs.readdirSync(site))if(script.test(name))addScript(site,name);
  if(!files.has(previous))throw Error('Missing previous script: '+previous);
  addScript(build,next);

  // mkdir fails for an existing directory or symlink, including the live Atelier link.
  fs.mkdirSync(output);
  fs.mkdirSync(path.join(output,'licenses'));
  fs.mkdirSync(path.join(output,version));
  files.set('index.html',html);
  for(const [name,bytes] of files)fs.writeFileSync(path.join(output,name),bytes,{flag:'wx'});
  return {previous,next,files:[...files.keys()]};
}

if(require.main===module){
  const [site,output]=process.argv.slice(2);
  if(!site||!output)throw Error('Usage: node stage-site.cjs <offline-site> <new-output>');
  console.log(stage(site,output));
}
module.exports={stage};
