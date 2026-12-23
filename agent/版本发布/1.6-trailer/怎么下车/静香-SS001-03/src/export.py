"""Export independent SS001 Blockbench projects, Bedrock/YSM archives and GLB.
No animation data is generated. All sibling paths within a YSM zip are relative.
"""
import json, hashlib, uuid, base64, math, struct, copy, zipfile, argparse
from collections import defaultdict
from pathlib import Path
from core import ROOT, build, vec, FACES, BBFACE, jsonbytes, save, rnd

def id_for(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'urn:niijima:static:ss001:'+s))
def flipped(p):
    x,y,z=p
    return [-x,y,z]
def segment(m,arm):
    """Separate first-person geometry, retaining the same local coordinates."""
    take=set()
    for name,info in m.bones.items():
        if not arm or name in ('LeftArm','RightArm') or info['parent'] in take:
            take.add(name)
    return {name:dict(info,parent=info['parent'] if info['parent'] in take else None)
            for name,info in m.bones.items() if name in take}
def faces(m,box,native):
    d={}
    for key in FACES:
        label=BBFACE.get(key,key)
        x,y,w,h=m.uv[box['f'][key]]
        # Bedrock's up/down UV rectangles are rotated by 180° in Blockbench.
        if native:
            rect=[x,y,x+w,y+h]
            if key in ['up','down']:rect=rect[2:]+rect[:2]
            d[label]={'uv':rect,'texture':0}
        else:
            d[label]={'uv':[x,y],'uv_size':[w,h]}
    return d
def bedrock(m,tag,arm=False):
    groups=segment(m,arm)
    for b in m.boxes:
        if b['bone'] not in groups:continue
        x,y,z=b['r']
        c=dict(origin=vec([v-s/2 for v,s in zip(b['c'],b['s'])]),size=b['s'],uv=faces(m,b,False))
        if any(b['r']):
            # X/Y are negated by the Bedrock parser, whereas yaw and roll
            # change sign when reflecting Blockbench X.
            c.update(pivot=b['p'],rotation=[-x,y,-z])
        groups[b['bone']].setdefault('cubes',[]).append(c)
    for b in groups.values():
        if b['parent'] is None:del b['parent']
    meta=dict(identifier='geometry.'+tag+('_arm' if arm else ''),texture_width=m.side,
              texture_height=m.side,visible_bounds_width=3,visible_bounds_height=3.75,
              visible_bounds_offset=[0,1.28,0])
    return {'format_version':'1.12.0','minecraft:geometry':[dict(description=meta,bones=list(groups.values()))]}
def bbmodel(m,tag,arm=False):
    name=tag+('_arm' if arm else '')
    groups=segment(m,arm)
    def uid(i):return id_for(name+'/'+str(i))
    nodes={}
    out=[]
    for j,(n,grp) in enumerate(groups.items()):
        p=grp['parent']
        group=dict(name=n,origin=flipped(grp['pivot']),rotation=[0,0,0],uuid=uid(n),
                   color=j%8,export=True,isOpen=False,visibility=True,children=[])
        nodes[n]=group
        (out if p is None else nodes[p]['children']).append(group)
    counts=defaultdict(int)
    boxes=[]
    for i,b in enumerate(m.boxes):
        bone=b['bone']
        if bone not in groups:continue
        center=flipped(b['c'])
        size=b['s']
        x,y,z=b['r']
        counts[bone]+=1
        e={'name':bone+'_%03d'%counts[bone],'box_uv':False,'rescale':False,'locked':False,
           'from':vec([a-h*.5 for a,h in zip(center,size)]),'to':vec([a+h*.5 for a,h in zip(center,size)]),
           'autouv':0,'rotation':[x,-y,-z],'origin':flipped(b['p']),'uuid':uid(i),
           'color':nodes[bone]['color'],'export':True,'visibility':True,'type':'cube',
           'faces':faces(m,b,True)}
        boxes.append(e)
        nodes[bone]['children'].append(e['uuid'])
    tex=dict(name='ss001.png',id='0',uuid=uid('ss001_texture'),path='',source='data:image/png;base64,'+base64.b64encode(m.raw).decode('ascii'),
             width=m.side,height=m.side,uv_width=m.side,uv_height=m.side,render_mode='default',
             visible=True,particle=False,mode='bitmap',internal=True,saved=False)
    return dict(meta=dict(format_version='4.10',model_format='bedrock',box_uv=False),name=name,
                model_identifier=name,visible_box=[3,3.75,1.28],variable_placeholders='',
                resolution={'width':m.side,'height':m.side},elements=boxes,outliner=out,textures=[tex])
def glb(m,tag):
    """Separate group per part. Right handed glTF uses Z facing the viewer."""
    raw=bytearray()
    views=[]; acc=[]; meshes=[]; nodes=[]; roots=[]; indices={}
    unit=.70/16
    def block(data,target=None):
        while len(raw)%4:raw.append(0)
        view=dict(buffer=0,byteOffset=len(raw),byteLength=len(data))
        if target:view['target']=target
        views.append(view)
        raw.extend(data)
        return len(views)-1
    def accessor(data,d,fmt='f',bounds=False):
        binary=struct.pack('<%d%s'%(len(data),fmt),*data)
        view=block(binary,34963 if d==1 else 34962)
        a=dict(bufferView=view,componentType=5126 if fmt=='f' else 5123,count=len(data)//d,
               type={1:'SCALAR',2:'VEC2',3:'VEC3'}[d])
        if bounds:
            vals=struct.unpack('<%df'%len(data),binary)
            a['min']=[min(vals[i::d]) for i in range(d)]
            a['max']=[max(vals[i::d]) for i in range(d)]
        acc.append(a)
        return len(acc)-1
    bygroup=defaultdict(list)
    for q in m.quads:bygroup[q['bone']].append(q)
    def translate(p,o):
        return [(p[0]-o[0])*unit,(p[1]-o[1])*unit,-(p[2]-o[2])*unit]
    for name,grp in m.bones.items():
        i=len(nodes)
        indices[name]=i
        p=grp['parent']
        if p:nodes[indices[p]].setdefault('children',[]).append(i)
        else:roots.append(i)
        offset=m.bones[p]['pivot'] if p else (0,0,0)
        node=dict(name=name,translation=translate(grp['pivot'],offset))
        nodes.append(node)
        if not bygroup[name]:continue
        coords=[];uvs=[];norms=[];ix=[]
        for f in bygroup[name]:
            j0=len(coords)//3
            # Use the center of an outermost subtexel to guard against bleeding.
            um=sum(a[0] for a in f['uv'])*.25
            vm=sum(a[1] for a in f['uv'])*.25
            for (u,v),xyz in zip(f['uv'],f['p']):
                coords.extend(translate(xyz,grp['pivot']))
                nx,ny,nz=f['n']
                norms.extend([nx,ny,-nz])
                uvs.extend([(u+math.copysign(.002,um-u))/m.side,
                            (v+math.copysign(.002,vm-v))/m.side])
            ix.extend([j0,j0+2,j0+1,j0,j0+3,j0+2])
        assert max(ix)<65535
        attrs=dict(POSITION=accessor(coords,3,bounds=True),NORMAL=accessor(norms,3),TEXCOORD_0=accessor(uvs,2))
        node['mesh']=len(meshes)
        meshes.append(dict(name=name,primitives=[dict(attributes=attrs,indices=accessor(ix,1,'H'),material=0,mode=4)]))
    pngview=block(m.raw)
    payload=dict(asset=dict(version='2.0',generator='SS001 static cuboid exporter'),scene=0,
        scenes=[dict(name=tag,nodes=roots)],nodes=nodes,meshes=meshes,
        materials=[dict(name='SS001',alphaMode='MASK',alphaCutoff=.5,doubleSided=False,
            pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.92))],
        textures=[dict(sampler=0,source=0)],samplers=[dict(magFilter=9728,minFilter=9728,wrapS=33071,wrapT=33071)],
        images=[dict(name='ss001',mimeType='image/png',bufferView=pngview)],accessors=acc,
        bufferViews=views,buffers=[dict(byteLength=len(raw))])
    j=jsonbytes(payload);j+=b' '*((-len(j))%4)
    raw+=b'\0'*((-len(raw))%4)
    return struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(raw),len(j),b'JSON')+j+struct.pack('<I4s',len(raw),b'BIN\x00')+raw

def packzip(file,paths):
    with zipfile.ZipFile(file,'w') as z:
        for arc,src in paths:
            item=zipfile.ZipInfo(arc,(2026,12,23,0,0,0))
            item.compress_type=zipfile.ZIP_DEFLATED
            item.external_attr=0o100644<<16
            z.writestr(item,src.read_bytes(),compresslevel=8)
def title(v):
    return 'shizuka_ss001_0%d'%v
def export(v,root):
    m=build(v)
    tag=title(v)
    dest=root/tag
    dest.mkdir(parents=True,exist_ok=True)
    m.draft(ROOT/'check'/('0'+str(v)))
    skin='ss001'
    pack=dest/'ysm'/tag
    (pack/'textures').mkdir(parents=True,exist_ok=True)
    (pack/'textures'/'ss001.png').write_bytes(m.raw)
    setup=dict(spec=2,metadata=dict(name='最上静香 SS001 · '+'03 偏建模'),
        properties=dict(height_scale=.7,width_scale=.7,default_texture=skin),
        files=dict(player=dict(model=dict(main='models/main.json',arm='models/arm.json'),
                              texture=['textures/ss001.png'])))
    (pack/'ysm.json').write_text(json.dumps(setup,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    for arm in (False,True):
        basename='arm' if arm else 'main'
        save(pack/'models'/(basename+'.json'),bedrock(m,tag,arm))
        save(dest/(tag+('_arm' if arm else '')+'.bbmodel'),bbmodel(m,tag,arm))
    (dest/(tag+'.glb')).write_bytes(glb(m,tag))
    packzip(dest/(tag+'.zip'),[(p.relative_to(pack).as_posix(),p) for p in sorted(pack.rglob('*')) if p.is_file()])
    save(ROOT/'check'/('0'+str(v))/'atlas.json',m.uv)
    print(tag,'exported',len(m.tiles),'tiles',sum(b['bone'].endswith(('Arm','Hand','Cuff')) for b in m.boxes),'arm pieces')
    return dest
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('variant',type=int,nargs='?',default=3,choices=[3])
    cli.add_argument('--out',type=Path,default=ROOT/'models')
    args=cli.parse_args()
    export(args.variant,args.out)
