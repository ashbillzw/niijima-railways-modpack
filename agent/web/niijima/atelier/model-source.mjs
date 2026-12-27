// The release serves our own prebuilt static GLBs. The local viewer still uses server.py.
export function unpackGLB(raw){
  const header=new DataView(raw);
  if(raw.byteLength<28||header.getUint32(0,true)!==0x46546c67||header.getUint32(4,true)!==2||header.getUint32(8,true)!==raw.byteLength)
    throw Error('模型文件不完整');
  const n=header.getUint32(12,true);
  const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(raw,20,n)));
  if(!doc.meshes?.length||!doc.images?.length)throw Error('模型文件不完整');
  const view=(i,Type=Uint8Array)=>{
    const v=doc.bufferViews[i];
    return new Type(raw,28+n+v.byteOffset,v.byteLength/Type.BYTES_PER_ELEMENT);
  };
  const attr=(i,Type=Float32Array)=>view(doc.accessors[i].bufferView,Type);
  function uv(i){
    const arr=attr(i).slice();
    for(let j=1;j<arr.length;j+=2)arr[j]=1-arr[j];
    return arr;
  }
  const textures=Object.fromEntries(doc.images.map(img=>[img.name,new Blob([view(img.bufferView)],{type:img.mimeType})]));
  const parts=doc.meshes.map(({name,primitives})=>{
    const a=primitives[0].attributes;
    const indices=new Uint16Array(primitives.reduce((n,p)=>n+doc.accessors[p.indices].count,0));
    let offset=0;
    const groups=primitives.map(p=>{
      const block=attr(p.indices,Uint16Array);
      indices.set(block,offset);offset+=block.length;
      const m=doc.materials[p.material];
      const extra=doc.textures[m.extras.highlightTexture]?.name;
      return {count:block.length,main:m.name,extra,alpha:m.alphaMode==='BLEND',cut:m.extras.cut};
    });
    return {name,groups,indices,position:attr(a.POSITION),normal:a.NORMAL==null?null:attr(a.NORMAL),
      uv:uv(a.TEXCOORD_0),uv1:uv(a.TEXCOORD_1)};
  });
  if(!parts.some(p=>p.indices.length>=3&&p.position.length>=9&&p.groups.some(g=>textures[g.main])))
    throw Error('模型文件不完整');
  return {textures,parts,notes:doc.extras.notes,glb:new Uint8Array(raw)};
}

const folder=typeof document==='undefined'?null:document.documentElement.dataset.assets;
export const catalogURL=folder?folder+'/catalog.json':'/api/catalog';
export const thumbURL=name=>folder?folder+'/thumb/'+name+'.png':'/thumb/'+name;
export async function readModel(id,style,signal){
  const url=folder?folder+'/model/'+id+'-'+style+'.glb':'/model/'+id+'/'+style;
  const r=await fetch(url,folder?{signal}:{signal,headers:{'X-MLTD':'viewer'}});
  if(!r.ok)throw Error(folder?'模型加载失败':(await r.json()).error||'无法加载模型');
  if(!folder)return r.json();
  const bytes=await r.arrayBuffer();
  try{return unpackGLB(bytes);}
  catch{throw Error('模型文件不完整');}
}
