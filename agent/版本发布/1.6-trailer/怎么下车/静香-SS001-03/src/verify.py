"""Validation for the SS001 cube authoring subset, no Blockbench/MC invocation.

Read the packed Bedrock model and the editable Blockbench project independently.
Resolve each face's corners using Blockbench's axis convention, transform it about
the actual pivot, and check all positions, UVs and outward normals against the
reference scene and the independently re-read GLB, including the arm-only subset.
"""
from pathlib import Path
from collections import defaultdict, Counter
from math import cos, sin, radians, dist, isfinite
from zipfile import ZipFile
import json, struct, base64, hashlib, sys
ROOT=Path(__file__).resolve().parents[1]
LABELS=('north','south','west','east','up','down')
NORMALS=((0,0,-1),(0,0,1),(-1,0,0),(1,0,0),(0,1,0),(0,-1,0))
def check(claim,what):
    if not claim:raise ValueError(what)
def grouped(asset):
    groups=defaultdict(list)
    for face in asset['quads']:groups[face['bone']].append(face)
    return groups
def reflect(v):
    return [-v[0],v[1],v[2]]
def close(a,b,eps=2.e-6):
    return len(a)==len(b) and dist(a,b)<=eps
def orient(pt,about,angles,normal=False):
    # Quaternion-equivalent ZYX product in editor coordinates, evaluated directly.
    rx,ry,rz=[radians(f) for f in angles]
    X,Y,Z=cos(rx),cos(ry),cos(rz)
    sx,sy,sz=sin(rx),sin(ry),sin(rz)
    i,j,k=(0,0,0) if normal else about
    a,b,c=pt[0]-i,pt[1]-j,pt[2]-k
    pos=[i+Z*Y*a+(Z*sy*sx-sz*X)*b+(Z*sy*X+sz*sx)*c,
         j+sz*Y*a+(sz*sy*sx+Z*X)*b+(sz*sy*X-Z*sx)*c,
         k-sy*a+Y*sx*b+Y*X*c]
    return reflect(pos)
def resolve(d,authored,companion,k,stats):
    lo,hi=d['from'],d['to']
    org,ang=d['origin'],d['rotation']
    check(all(hi[i]-lo[i]>.0001 and isfinite(hi[i]+lo[i]) for i in range(3)),'invalid cube bounds')
    check(set(d['faces'])==set(LABELS),'missing face')
    x,y,z=lo
    X,Y,Z=hi
    # Coordinates of the four texture corners in editor space.
    facets={
      'north':[(X,Y,z),(x,Y,z),(x,y,z),(X,y,z)],
      'south':[(x,Y,Z),(X,Y,Z),(X,y,Z),(x,y,Z)],
      'east':[(X,Y,Z),(X,Y,z),(X,y,z),(X,y,Z)],
      'west':[(x,Y,z),(x,Y,Z),(x,y,Z),(x,y,z)],
      'up':[(x,Y,z),(X,Y,z),(X,Y,Z),(x,Y,Z)],
      'down':[(x,y,Z),(X,y,Z),(X,y,z),(x,y,z)]}
    for i,(label,n) in enumerate(zip(LABELS,NORMALS)):
        q=d['faces'][label]
        u,v,U,V=q['uv']
        check(q['texture']==0 and min(u,v,U,V)>=0 and max(u,v,U,V)<=k and u!=U and v!=V,'bad UV')
        coords=[orient(pt,org,ang) for pt in facets[label]]
        uv=[[u,v],[U,v],[U,V],[u,V]]
        if label in ['up','down']:
            coords=coords[2:]+coords[:2];uv=uv[2:]+uv[:2]
        nx=orient(n,org,ang,True)
        for reference in (authored[i],companion[i]):
            error=max(dist(a,b) for a,b in zip(coords,reference['p']))
            stats['max_error_units']=max(stats['max_error_units'],error)
            check(error<=.000008,('position mismatch',label,d['name'],error))
            check(close(nx,reference['n'],.000003),('normal mismatch',d['name']))
            check(all(close(a,b) for a,b in zip(uv,reference['uv'])),('UV mismatch',label,d['name']))
        stats['face_count']+=1
def parse_zip(tag,path,ink):
    with ZipFile(path/(tag+'.zip')) as z:
        check(not z.testzip(),'bad CRC')
        check(set(z.namelist())=={'ysm.json','models/main.json','models/arm.json','textures/ss001.png'}
              and len(z.namelist())==4,'bad packed members')
        for rel in z.namelist():
            check(z.read(rel)==(path/'ysm'/tag/rel).read_bytes(),('folder and ZIP differ',rel))
        spec=json.loads(z.read('ysm.json'))
        check(spec['spec']==2 and spec['properties']['default_texture']=='ss001','manifest or default')
        check(spec['properties']['height_scale']==spec['properties']['width_scale']==.7,'scale')
        files=spec['files']['player']
        check(set(files)=={'model','texture'} and set(files['model'])=={'main','arm'},'YSM entries')
        check(files['texture']==['textures/ss001.png'] and z.read(files['texture'][0])==ink,'skin content')
        return {role:json.loads(z.read(model)) for role,model in files['model'].items()}
def tree(bb):
    # Map nested outliner UUID references, preserving sibling element order.
    objs={e['uuid']:e for e in bb['elements']}
    check(len(objs)==len(bb['elements']),'duplicate cube UUID')
    names={};parentage={};ids=set(objs);buckets=defaultdict(list);seen=set()
    def walk(items,par=None):
        for node in items:
            if type(node) is str:
                check(node in objs and node not in seen and par is not None,'orphan or repeated object')
                seen.add(node);buckets[par].append(objs[node])
                continue
            name=node['name']
            check(name not in names and node['uuid'] not in ids,'duplicate group')
            check(node['rotation']==[0,0,0],'unexpected group rotation')
            ids.add(node['uuid']);names[name]=node['origin'];parentage[name]=par
            walk(node['children'],name)
    walk(bb['outliner'])
    check(seen==set(objs),'unused element')
    return names,parentage,buckets
def as_bb(cube):
    a,b,c=cube['origin'];sx,sy,sz=cube['size']
    rx,ry,rz=cube.get('rotation',[0,0,0])
    res={'name':'Bedrock','from':[-a-sx,b,c],'to':[-a,b+sy,c+sz],
         'origin':reflect(cube.get('pivot',[0,0,0])),'rotation':[-rx,-ry,rz],'faces':{}}
    for lab,t in cube['uv'].items():
        x,y=t['uv'];w,h=t['uv_size']
        r=[x,y,x+w,y+h]
        if lab in ('up','down'):r=r[2:]+r[:2]
        res['faces'][lab]={'uv':r,'texture':0}
    return res
def verify(v):
    base=ROOT/'check'/v;tag='shizuka_ss001_'+v
    path=ROOT/'models'/tag
    authored=grouped(json.loads((base/'scene.json').read_bytes()))
    glb=grouped(json.loads((ROOT/'check'/'glbproof'/v/'scene.json').read_bytes()))
    ink=(base/'texture.png').read_bytes()
    check(ink[:8]==b'\x89PNG\r\n\x1a\n','PNG header')
    w,h=struct.unpack_from('>II',ink,16)
    check(w==h and w in (256,512,1024),'resolution')
    reports={}
    pack=parse_zip(tag,path,ink)
    for role,geo in pack.items():
        arm=role=='arm'
        name=tag+('_arm' if arm else '')
        bb=json.loads((path/(name+'.bbmodel')).read_bytes())
        check(bb['meta']['model_format']=='bedrock' and not bb['meta']['box_uv'],'BB model format')
        check(not bb.get('animations') and not bb.get('animation_controllers'),'unexpected user animation')
        check(len(bb['textures'])==1 and bb['resolution']=={'width':w,'height':h},'BB skin setup')
        skin=bb['textures'][0]
        check(skin['source'].startswith('data:image/png;base64,') and not skin.get('path'),'unresolved texture')
        check(ink==base64.b64decode(skin['source'].split(',',1)[1],validate=True),'embedded skin')
        names,parents,items=tree(bb)
        check(geo['format_version']=='1.12.0' and len(geo['minecraft:geometry'])==1,'BEDROCK type')
        shape=geo['minecraft:geometry'][0];desc=shape['description']
        check(desc['identifier']=='geometry.'+name and desc['texture_width']==desc['texture_height']==w,'description')
        nodes=shape['bones']
        check(len(nodes)==len(names) and set(b['name'] for b in nodes)==set(names),'bone table')
        must={'LeftArm','LeftForeArm','LeftHand','LeftHandLocator','RightArm','RightForeArm','RightHand','RightHandLocator'}
        if arm:
            check(all(n.startswith(('Left','Right')) for n in names),'other data in first person')
            check({n for n,p in parents.items() if p is None}=={'LeftArm','RightArm'},'arm roots')
        else:
            must.update(['Root','Head','Body','LeftLeg','LeftForeLeg','RightLeg','RightForeLeg'])
            check(set(authored)==set(items) and set(glb)==set(items),'missing parts')
        check(must<=set(names),('missing expected groups',must-set(names)))
        stats=dict(group_count=len(nodes),boxes=0,face_count=0,max_error_units=0.0)
        sky=set()
        for bn in nodes:
            n=bn['name']
            if 'parent' in bn:check(bn['parent'] in sky and bn['parent']==parents[n],'tree mismatch')
            else:check(not parents[n],'root mismatch')
            check(close(reflect(bn['pivot']),names[n]),('pivot',n))
            sky.add(n)
            cubes=bn.get('cubes',[])
            check(len(cubes)==len(items[n]) and len(authored[n])==len(glb[n])==len(cubes)*6,('cube count',n))
            for j,(c,e) in enumerate(zip(cubes,items[n])):
                check(e['type']=='cube' and e['export'] and e['visibility'] and not e['box_uv'],'model flags')
                portable=as_bb(c)
                check(e['faces']==portable['faces'] and close(e['rotation'],portable['rotation']),'editor roundtrip flags')
                if any(e['rotation']):check(close(e['origin'],portable['origin']),'cube pivot')
                for f in (e,portable):
                    resolve(f,authored[n][j*6:j*6+6],glb[n][j*6:j*6+6],w,stats)
                stats['boxes']+=1
        stats['face_count_per_format']=stats.pop('face_count')//2
        stats['textures_equal']=True
        stats['archive_members_and_paths']=True
        reports[role]=stats
    return reports
if __name__=='__main__':
    targets=[f'{int(s):02d}' for s in sys.argv[1:]] or ['03']
    check(set(targets)<={'03'},'select 3')
    data={s:verify(s) for s in targets}
    (ROOT/'check'/'roundtrip.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(data,indent=2))
