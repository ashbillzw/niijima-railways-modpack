"""Static cuboid authoring. World coordinates are screen right, up and away.
Angles in degrees, Rz Ry Rx. Texture coordinates count pixels, origin at top-left.
Neither the reference model nor the concept images are included in these assets.
"""
import math, json, struct, zlib, uuid, base64, sys, hashlib, zipfile
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
SOURCES=ROOT / 'src'
FACES = {
    # Direction, then top-left, top-right, bottom-right, bottom-left, in half units
    'north': ((0,0,-1),((-1,1,-1),(1,1,-1),(1,-1,-1),(-1,-1,-1))),
    'south': ((0,0,1),((1,1,1),(-1,1,1),(-1,-1,1),(1,-1,1))),
    'east':  ((1,0,0),((1,1,-1),(1,1,1),(1,-1,1),(1,-1,-1))),
    'west':  ((-1,0,0),((-1,1,1),(-1,1,-1),(-1,-1,-1),(-1,-1,1))),
    'up':    ((0,1,0),((-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1))),
    'down':  ((0,-1,0),((-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)))
}
# Blockbench looks from the north along +Z. Its own X runs to viewer left.
BBFACE={'east':'west','west':'east'}
def rnd(x):
    return round(float(x),6)+0.0
def vec(v):
    assert len(v)==3 and all(math.isfinite(c) for c in v),v
    return tuple(map(rnd,v))
def rotate(q,angles):
    x,y,z=q
    a,b,c=map(math.radians,angles)
    sa,sb,sc=map(math.sin,(a,b,c))
    ca,cb,cc=map(math.cos,(a,b,c))
    y,z=ca*y-sa*z,sa*y+ca*z
    x,z=cb*x+sb*z,-sb*x+cb*z
    x,y=cc*x-sc*y,sc*x+cc*y
    return (x,y,z)
def world(q,piv,rot):
    return vec(tuple(a+b for a,b in zip(piv,rotate(tuple(x-y for x,y in zip(q,piv)),rot))))
def px(c):
    if isinstance(c,str):
        c=bytes.fromhex(c.lstrip('#'))
    if len(c)==3: return bytes(c)+b'\xff'
    assert len(c)==4,c
    return bytes(c)
def jsonbytes(d):
    return json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def save(path,d):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(jsonbytes(d))
def png(n,data):
    # Raw RGBA UV atlas, PNG filter 0: deterministic on all supported runtimes.
    def chunk(k,x):
        return struct.pack('>I',len(x))+k+x+struct.pack('>I',zlib.crc32(k+x))
    stream=b''.join(b'\0'+data[y*4*n:(y+1)*4*n] for y in range(n))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',n,n,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(stream,9))+chunk(b'IEND',b'')
class Model:
    def __init__(self,v):
        self.v=v
        self.bones={}
        self.boxes=[]
        self.tiles={}
        self.uv={}
        self.bone('Root',None,(0,0,0))
        h=23.45
        self.bone('Body','Root',(0,h,0))
        self.bone('UpperBody','Body',(0,h,0))
        self.bone('DownBody','Body',(0,h,0))
        self.bone('Head','UpperBody',(0,31.55,0))
    def bone(self,name,parent,pivot):
        assert name not in self.bones and (parent in self.bones or not parent),(name,parent)
        self.bones[name]=dict(name=name,parent=parent,pivot=vec(pivot))
        return name
    def tex(self,key,w,h,fn):
        assert w>=1 and h>=1,(w,h)
        raw=b''.join(px(fn(i,j)) for j in range(h) for i in range(w))
        tile=(w,h,raw)
        key=str(key)
        assert self.tiles.get(key,tile)==tile,('different texels with a shared name',key)
        self.tiles[key]=tile
        return key
    def tile(self,k):
        if isinstance(k,str) and k in self.tiles: return k
        color=px(k)
        name='solid_'+color.hex()
        if name not in self.tiles: self.tiles[name]=(2,2,4*color)
        return name
    def box(self,bone,center,size,color,rot=(0,0,0),pivot=None,faces=None):
        assert bone in self.bones,bone
        assert all(s>0.0001 for s in size),(bone,center,size)
        faces=faces or {}
        assert set(faces)<=set(FACES),(set(faces)-set(FACES))
        textures={f:self.tile(faces.get(f,color)) for f in FACES}
        self.boxes.append(dict(bone=bone,c=vec(center),s=vec(size),r=vec(rot),p=vec(pivot if pivot is not None else center),f=textures))
        return len(self.boxes)-1
    def atlas(self):
        # Pack shared tiles with one texel of extruded edge on all sides.
        used={k for b in self.boxes for k in b['f'].values()}
        order=sorted(used,key=lambda k:(-self.tiles[k][1],-self.tiles[k][0],k))
        for n in (256,512,1024,2048):
            x=y=row=0
            slots={}
            for key in order:
                w,h,data=self.tiles[key]
                if x+w+2>n:
                    y+=row
                    row=x=0
                if w+2>n or y+h+2>n: break
                slots[key]=(x+1,y+1,w,h)
                row=max(row,h+2)
                x+=w+2
            else: break
        assert len(slots)==len(used)
        a=bytearray(n*n*4)
        for key,(x,y,w,h) in slots.items():
            data=self.tiles[key][2]
            for off in range(-1,h+1):
                j=min(h-1,max(0,off))
                line=data[j*4*w:(j+1)*4*w]
                start=((y+off)*n+x-1)*4
                a[start:start+4*(w+2)]=line[:4]+line+line[-4:]
        self.uv=slots
        self.side=n
        self.pixels=bytes(a)
        self.raw=png(n,self.pixels)
    def surfaces(self):
        qs=[]
        for i,b in enumerate(self.boxes):
            for name,(normal,corners) in FACES.items():
                x,y,w,h=self.uv[b['f'][name]]
                ps=[]
                for k in corners:
                    xyz=tuple(c+sign*s/2 for c,s,sign in zip(b['c'],b['s'],k))
                    ps.append(world(xyz,b['p'],b['r']))
                qs.append(dict(bone=b['bone'],box=i,p=ps,n=vec(rotate(normal,b['r'])),
                     uv=[[x,y],[x+w,y],[x+w,y+h],[x,y+h]]))
        return qs
    def draft(self,out):
        out.mkdir(parents=True,exist_ok=True)
        self.atlas()
        (out/'texture.png').write_bytes(self.raw)
        self.quads=self.surfaces()
        save(out/'scene.json',dict(atlas='texture.png',quads=self.quads))
        print('SS001',self.v,len(self.bones),'groups',len(self.boxes),'cuboids',self.side,'atlas',len(self.quads),'quads')

def build(v,parts=('body','costume','head')):
    import importlib
    m=Model(v)
    for part in parts:
        importlib.import_module(part).build(m,v)
    for side in ('Left','Right'):
        name=side+'HandLocator'
        if name not in m.bones and side+'Hand' in m.bones:
            m.bone(name,side+'Hand',((1 if side=='Left' else -1)*5.55,19.8,-0.35))
    return m
if __name__=='__main__':
    parts=sys.argv[1:] or ['body','costume','head']
    build(3,parts).draft(ROOT/'check'/'03')
