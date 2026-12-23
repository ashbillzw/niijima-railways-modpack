"""SS001: faceted 03 head, painted in local UV coordinates.
Coordinates are absolute model units. Smiles, irises and highlights are static.
"""
from math import sqrt,sin,cos,radians,degrees,atan2,asin,exp
from core import rotate
H0='#24233f'
H1='#313052'
H2='#39395c'
H3='#444164'
H4='#53547b'
H5='#6c6a90'
def mix(ca,cb,t):
    a,b=bytes.fromhex(ca[1:]),bytes.fromhex(cb[1:])
    t=min(1,max(0,t))
    return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
def pin(val,lo,hi):return min(hi,max(lo,val))
def beam(m,bone,a,b,w,d,c,twist=0,faces=None):
    # Local -Y goes from the top anchor to the lower one.
    dx,dy,dz=[b[i]-a[i] for i in range(3)]
    l=sqrt(dx*dx+dy*dy+dz*dz)
    x,z=degrees(asin(-dz/l)),degrees(atan2(dx,-dy))
    rot=(x,0,z)
    if twist:
        mat=[rotate(rotate(q,(0,twist,0)),rot) for q in ((1,0,0),(0,1,0),(0,0,1))]
        rot=(degrees(atan2(mat[1][2],mat[2][2])),
             degrees(asin(pin(-mat[0][2],-1,1))),degrees(atan2(mat[0][1],mat[0][0])))
    m.box(bone,tuple((a[i]+b[i])*0.5 for i in range(3)),(w,l,d),c,rot=rot,faces=faces)
def blank(m):
    return m.tile('#00000000')
def decal(m,bone,x,y,z,w,h,tex,rot=(0,0,0)):
    m.box(bone,(x,y,z),(w,h,0.012),blank(m),rot=rot,faces={'north':tex})

# Faceted skin. The two temple planes turn away from the bridge of the nose.
# Eye artwork is parameterised in each plane's own coordinates, from the inner
# canthus to the outer lash. It therefore foreshortens on either side of the model.
PHI=16.45
CHIN=31.55
JAW_SLOPE=.332
CENTER=0.
BRIDGE=-3.509
def tilted(ay,az):
    """Decompose Ry(ay) Rz(az) into the project's Rz Ry Rx convention."""
    ay,az=radians(ay),radians(az)
    return tuple(degrees(q) for q in (atan2(sin(ay)*sin(az),cos(ay)),
                       asin(pin(sin(ay)*cos(az),-1,1)),atan2(sin(az),cos(az)*cos(ay))))
def cheek(sign,u,y,z=0):
    a=radians(PHI)
    return (CENTER+sign*(u*cos(a)-z*sin(a)),y,BRIDGE+u*sin(a)+z*cos(a))

def eye_art(u,v,sign):
    # u points outwards. All pigmentation is static.
    clear='#00000000'
    if not .018<u<.992:return clear
    t=(u-.513)/.469
    rise=pin((u-.684)/.265,0,1)**1.3
    rim=.131+.130*t*t+.118*max(-t,0)**5+.026*rise
    line=.258+.094*t*t+.040*max(-t,0)**5-.003*rise
    # A short warm crease where the lid meets the bridge.
    crease=.094+.109*((u-.326)/.275)**2-.022*(u-.208)
    if .059<u<.423 and abs(v-crease)<.0158*(1-((u-.241)/.182)**2):return '#e67940'
    # A fine uninterrupted sweep at the outer corner.
    if .455<u<.765 and .119+.023*((u-.565)/.209)**2<v<rim+.034:return '#19141a'
    if u<.046 or u>.957:return clear
    # A continuous inner point and a tapered outer flick on both faces.
    if rim<v<line:return '#19141a'
    wing=pin((v-.280)/.352,0,1)
    if .747+.017*sin(3.14159*wing)<u<.951-.198*wing**.87 and line-.054<v<.632:return '#19141a'
    if v<line or u>.805:return clear
    if u>.756+.017*sin(3.14159*wing) or u<.106+.380*(v-.491)**2:return clear
    bottom=.809-.178*max(0,(u-.511)/.244)**2-.076*max(0,(.249-u)/.145)**2
    if v>bottom:return clear
    # Narrow blue irises, lower part cut by a flat bottom lid.
    x=(u-.368)/.199
    y=(v-.477)/.449
    r=x*x+y*y
    if r>1:
        edge=.115+.249*(u-.630)
        if v-line<edge and u>.517:return mix('#b7adbf','#e9e4eb',.13+.55*(v-line)/edge)
        return mix('#d3cad3','#fffefe',.16+6.03*(v-line)) if v-line<.139 else '#fffefe'
    side=x*sign
    if abs((side+.410)/.284)**3.5+abs((y+.323)/.140)**3.5<1:return '#fffefd'
    if ((side-.027)/.088)**2+((y+.115)/.048)**2<1:return '#cbe6ff'
    if r>.903 or y>.74:return '#171435' if y<.17 else '#101e61'
    if (x/.340)**2+((y+.110)/.515)**2<1:return '#0a0b21'
    if y<.031:return mix('#100d25','#1a1c3b',(y+.64)*1.4)
    if y<.123:return mix('#191938','#262a60',y*7.5)
    u=abs(x)
    # Keep both cobalt facets visible next to the small cyan catchlight.
    if y<.133+.076*max(0,1-abs(u-.431)*4.57):return '#151734'
    if y<.190+.184*u:return '#1d2869'
    if y<.255+.297*abs(u-.399):return '#263493'
    if (x/.377)**2+((y-.644)/.197)**2<1:
        if u<.079 and .44<y<.574:return '#83e3ff'
        if y<.534+.168*u:return '#39bcff'
        return '#22b8fa' if y>.703 else '#40cfff'
    if u<.470-.058*y and y>.392+.157*u:
        return '#139ae5' if y>.554 else '#2159c6'
    if u<.662 and y>.322+abs(u-.466)*.82:return '#247bfc'
    if y>.423+.283*(u-.581):return mix('#2d55e0','#5699fc',(y-.401)*3.32)
    return '#2c42c9'

def face(m,v):
    skin='#ffe5d2'
    m.bone('Face','Head',(0,CHIN,0))
    m.bone('Mouth','Face',(CENTER,32.597,BRIDGE))
    m.bone('Expression','Face',(CENTER,34.33,BRIDGE))
    m.box('Face',(0,35.352,.124),(4.219,5.147,5.226),'#ffdbc3',faces={'down':'#e9a678','west':'#ffcfad'})
    m.box('Face',(CENTER,32.160,-2.456),(.363,1.141,1.950),skin,faces={'down':'#efb092'})
    for s in (-1,1):
        label='Left' if s==1 else 'Right'
        sw,sh=106,234
        def pigment(x,y):
            u=(x+.5)/sw
            if s<0:u=1-u
            h=37.655-6.111*(y+.5)/sh
            edge=h-CHIN-u*2.610*JAW_SLOPE
            contour=2.165+pin((h-32.31)*.202,-.064,.439)
            if u*2.610>contour:return '#00000000'
            if edge<-.002:return '#00000000'
            if edge<.034:return '#fff0dc'
            # The hair under the swept lock follows the forehead on both
            # temples, avoiding a skin-coloured speck in the high parting.
            if h>37.12-.72*u+.104*cos(14*u):return '#333253'
            v=(37.657-h)/5.257
            color=mix('#ffe3d0','#ffcda9',max(0,(u-.89)*1.78)+pin((.34-v)*.42,0,.25))
            # The blush is baked into the opaque cheek, with no offset rectangle.
            f=.080*exp(-1.35*((u-.710)/.296)**2-1.48*((v-.807)/.082)**2)
            return tuple(round(a*(1-f)+b*f) for a,b in zip(color,(254,128,114)))
        half=m.tex('forehead_'+label,sw,sh,pigment)
        # Two flat, sloping temple planes, meeting at the nose.
        m.box('Face',cheek(s,.996,35.029+s*.001,1.426),(2.019,5.257,2.76),skin,rot=(0,-s*PHI,0),
              faces={'down':'#f8cba6','south':'#ebad96'})
        m.box('Face',cheek(s,1.304,34.5995+s*.001,.031),(2.610,6.111,.064),blank(m),
              rot=(0,-s*PHI,0),faces={'north':half})
        m.box('Face',cheek(s,1.892,33.504,.563),(.582,2.117,.962),skin,
              rot=tilted(-s*PHI,-s*9.6),faces={'down':'#f1c3a9','east' if s>0 else 'west':'#ffd7bc'})
        # A shallow front bevel follows the cheek angle. The central wedge and
        # rear blocks close the underside without crossing the midline.
        a=s*degrees(atan2(JAW_SLOPE,1))
        local=rotate((s*1.204,.375,0),(0,0,a))
        m.box('Face',cheek(s,abs(local[0]),CHIN+local[1],.468+s*.0009),(2.027,.75,.818),skin,
              rot=tilted(-s*PHI,a),faces={'down':'#f6c29f','west' if s==-1 else 'east':'#fed1b7'})
        local=rotate((s*1.122,.658,0),(0,0,a))
        m.box('Face',(CENTER+local[0],CHIN+local[1]+.129,-1.254+s*.0012),(2.233,1.316,2.784),
              '#ffd6b9',rot=(0,0,a),faces={'down':'#ffc4a1','north':skin})
        # Separate eyelash sheets may be repainted in Blockbench.
        eye=label+'Eye'
        ex=1.657
        ey=34.417
        m.bone(eye,'Expression',cheek(s,ex,ey))
        iw,ih=188,167
        img=m.tex('iris_'+label,iw,ih,lambda i,j:eye_art((i+.5)/iw if s>0 else 1-(i+.5)/iw,(j+.5)/ih,s))
        decal(m,eye,*cheek(s,ex,ey,-.002),1.809,1.674,img,(0,-s*PHI,0))
        # A low, level brow and three very light slashes of blush.
        brow='#30243d'
        m.box('Expression',cheek(s,1.636,35.450,-.008),(1.655,.057,.023),brow,rot=tilted(-s*PHI,3.25*s))
        for i in range(3):
            m.box('Expression',cheek(s,1.594+i*.209,33.504+(.018 if i==1 else 0),-.006),
                (.025,.199 if i!=1 else .234,.019),'#ffb19b',rot=tilted(-s*PHI,s*21.2))
        # Keep the ear in front of the back curtain and behind the sidelock.
        m.box('Face',(s*2.845,33.654,-1.295),(.542,1.030,.905),'#fac6a5',rot=(0,0,-s*2.2))
        m.box('Face',(s*3.059,33.640,-1.306),(.140,.742,.606),'#e9a27f',rot=(0,0,-s*2.8))
        m.box('Face',(s*2.828,33.073,-1.409),(.347,.476,.752),'#ffd3b2',rot=(0,0,-s*43))
    # Delicate, relatively straight line. A slight rise at the corners only.
    def smile(i,j):
        x=(i+.5)/84
        y=(j+.5)/22
        u=2*x-1
        baseline=.586-.158*u**2-.134*u**8
        weight=.103-.018*u**4
        if abs(baseline-y)<weight:return '#822913'
        if -.132<y-baseline<.319 and abs(u)<.954:return '#fffdf7'
        return '#00000000'
    decal(m,'Mouth',CENTER,32.646,BRIDGE-.006,.805,.185,m.tex('closed_smile',84,22,smile))
    # The lateral surfaces of one centred strip carry mirrored nose accents.
    # Their projection collapses on the midline and opens up on either turn.
    # Static 3D mesh and UV only. No material switch or camera driver.
    m.bone('Nose','Expression',(CENTER,33.485,BRIDGE))
    def mark(i,j,side):
        t=(i+.5)/52
        if side>0:t=1-t
        v=(j+.5)/32
        if .298<v<.853 and .537+.068*v<t<.614+.36*max(0,1-((v-.605)/.296)**2):
            return '#ffab84' if v<.70 else '#f59067'
        if .082<v<.60 and .218+.731*v<t<.375+.987*v:
            return '#fffefd' if t>.416 else '#fff3df'
        if .143<t<.675 and .043+.309*t<v<.927-.134*t:return '#ffe6d3'
        return '#00000000'
    m.box('Nose',(CENTER,33.503,BRIDGE-.139),(.018,.273,.423),blank(m),
          faces={'east':m.tex('nose_east',52,32,lambda i,j:mark(i,j,1)),
                 'west':m.tex('nose_west',52,32,lambda i,j:mark(i,j,-1))})

def strand_map(m,k,c,shine=.24,side=False,da=0):
    """Painted bands run across the lock, never mapped to the whole head."""
    w,h=(12,43) if not side else (12,68)
    def fn(i,j):
        u=(i+.5)/w
        v=(j+.5)/h
        t=v-shine-.023*sin(u*4+da*.4)
        if -.029<t<.013 and .14<u<.85 and not side:
            return mix(H4,'#8985b8',.63 if i<8 else .31)
        if t<-.035 and t>-.084 and .22<u<.4 and not side and da%4==0:
            return H4
        a=1.25*u**3+.084*sin(v*3.14)+.17*v
        if u<.1:return mix(c,H4,.34)
        if .11<u<.24 and v<.8:return mix(c,H5,.17)
        if t>-.18 and t<.13 and .15<u<.5 and side:return mix(c,H4,.24)
        return mix(c,H0,.41*a)
    return m.tex(k,w,h,fn)

def comb(m,k,c,w=16,h=72,shine=.237,radius=.073,glint=.74,light=.22):
    # Large graphic glints painted across contiguous locks, not a repeating
    # broken line. Deep narrow edges keep the fringe readable at player size.
    def fn(i,j):
        u=(i+.5)/w
        v=(j+.5)/h
        if k in ('bang4','bang5','bang7','bang8'):
            stop={'bang4':.936,'bang5':.951,'bang7':.955,'bang8':.941}[k]
            if abs(v-stop)<.0087:return '#241829'
        if j==h-1:return mix(c,'#11102a',.54)
        if i==0 or i==w-1:return mix(c,'#121027',.58 if i==0 else .42)
        if radius and .146<u<.883 and abs(v-shine)<radius:
            return mix(c,'#8285c2',glint if i<w-3 else glint*.72)
        if radius and .323<u<.385 and .0<v-shine-radius<.027:return mix(c,'#7377ae',.48)
        if u<.16:return mix(c,'#7b7fa6',.236)
        if u>.875:return mix(c,'#212034',.217)
        if v<.49:return mix(c,'#625f92',light*(.94-v))
        return mix(c,'#19182f',.27*(v-.49))
    return m.tex(k,w,h,fn)

def bangs(m,v):
    m.bone('Crown','Head',(0,36.8,0))
    m.bone('Fringe','Head',(0,37.7,-3.2))
    m.bone('BackHair','Head',(0,37,2))
    # Flat top of the cut, longer over the occiput, beveled on all four sides.
    m.box('Crown',(0,37.329,.011),(6.174,2.012,5.118),H1)
    m.box('Crown',(0,38.590,.073),(4.615,1.935,5.018),H2,rot=(-6.45,0,0),
             faces={'up':'#555584','west':'#414168','east':'#34355b'})
    for s in (-1,1):
        # The shoulder panels share the top's pitched ridge.
        a,b=radians(-6.45),radians(47.7)
        angles=tuple(map(degrees,(atan2(cos(b)*sin(a),cos(a)),asin(s*sin(b)*sin(a)),
                    atan2(-s*sin(b)*cos(a),cos(b)))))
        m.box('Crown',(s*2.281,38.527,.084),(1.517,1.416,4.994),H2,rot=angles,
             faces={'up':'#484978','east' if s>0 else 'west':'#393a60'})
    def browcap(i,j):
        x=abs((i+.5)/164*2-1);v=(j+.5)/58
        # visible dark root where the fringe separates at the crown
        left=.227+.013*(v-.257)
        right=.506+1.027*(v-.312)
        if .256<v<.594 and left<x<right and x>.224+1.949*max(0,v-.352):
            return '#14132f' if v>.281 else '#111027'
        if j<1:return '#60618b'
        return mix('#414265','#302e4e',v*.80+.12*x)
    cap=m.tex('frontal_arc',164,58,browcap)
    beam(m,'Crown',(0,39.190,-2.347),(0,37.435,-2.879),4.598,.391,H2,faces={'north':cap})
    m.box('Crown',(0,37.611,-3.127),(2.212,.921,.557),'#373453',rot=(8,0,0))
    m.box('Crown',(0,37.415,-2.725),(3.564,1.151,.276),'#383556',rot=(6.7,0,0))
    m.box('Crown',(0,38.653,2.752),(4.645,1.136,1.239),H2,rot=(-29,0,0),faces={'up':H3})
    for s in (-1,1):
        m.box('Crown',(2.419*s,37.838,-2.077),(1.182,1.053,1.016),H2,rot=(11,-s*17,0),faces={'up':H3})
        # Close the tiny slit between the long temple piece and the sweep.
        m.box('Crown',(s*1.982,37.141,-2.819),(.713,1.216,.321),H1,
              rot=(1.8,-s*15.917,s*8.2))
    # Local cross sections follow the turn of the forehead. Five central cuts,
    # two heavier diagonals and long, tapered framing pieces on either side.
    locks=[
      (-2.639,-3.247,38.516,33.842,.735,.717,-2.538, 14,H1),
      (-2.276,-2.676,38.437,33.515,.645,.692,-3.208, 8,H2),
      (-1.833,-2.862,38.312,35.516,.903,.295,-2.764,6,H1),
      (-1.239,-2.851,38.194,35.136,.833,.341,-3.183,6,H2),
      (-.839,-1.351,38.107,35.276,.384,.157,-3.477,5,H2),
      (-.423,-.757,38.064,35.259,.374,.131,-3.542,2,H2),
      (-.040,-.160,38.105,35.252,.513,.161,-3.645,0,H2),
      (.349,.653,38.102,35.282,.307,.124,-3.550,-2,H2),
      (.767,1.157,38.151,35.280,.327,.155,-3.473,-4,H2),
      (1.196,2.801,38.192,35.207,.802,.314,-3.164,-6,H2),
      (1.789,2.759,38.384,35.71,.872,.274,-2.663,-12,H1),
      (2.288,2.609,38.537,33.440,.538,.638,-2.921,-11,H2),
      (2.593,3.031,38.411,33.488,.554,.669,-2.389,-19,H1)]
    for j,(a,b,top,end,w,d,z,theta,c) in enumerate(locks):
        y=37.388+.411*(abs(a)/2.77)**1.83+.049*sin(3.44*j)
        if j in (1,11):
            # Longer framing pieces fold inward at the temples.
            mid=(-2.994,35.397,-3.188) if j==1 else (2.851,35.402,-2.963)
            tip=(-2.719,end,-3.222) if j==1 else (2.478,end,-3.085)
            foot=.88 if j==1 else .942
            tex=comb(m,'bang'+str(j),c,shine=(top-y)/(top-mid[1]),radius=.201/(top-mid[1]),glint=.525)
            beam(m,'Fringe',(a,top,z+.147),(mid[0],mid[1]-.085,mid[2]),w,d,c,twist=theta,
                 faces={'north':tex,'east':H1,'west':H1,'down':H1})
            bottom=comb(m,'bang_end'+str(j),c,shine=0,radius=0,light=.055)
            beam(m,'Fringe',(mid[0],mid[1]+.095,mid[2]+.007),tip,w*foot,d*.991,c,twist=theta,
                 faces={'north':bottom,'east':H1,'west':H1,'down':'#171633'})
        else:
            tex=comb(m,'bang'+str(j),c,shine=(top-y)/(top-end),radius=.182/(top-end),glint=.42 if j%2==0 else .57)
            if j in (3,9):
                root=z-.011
                tip=z+(.166 if j==3 else .197)
            else:
                root=z+.155
                tip=z-.011
            beam(m,'Fringe',(a,top,root),(b,end,tip),w,d,c,twist=theta,
                 faces={'north':tex,'east':H1,'west':H1,'down':'#171633'})
            if j in (3,9):
                # Delicate edges on a broad falling lock, to keep the skin
                # opening soft without breaking the continuity of the strand.
                box=m.boxes[-1];side=-1 if j==3 else 1
                def sweep(i,jj):
                    u=(i+.5)/48
                    if side<0:u=1-u
                    v=(jj+.5)/140
                    t=.266-.247*sin(v*3.14)**1.22
                    if u<t:return '#00000000'
                    if u<t+.036:return '#21213b'
                    if .150<v<.259 and .252<u<.844:return '#676999'
                    return mix(H2,'#1f1e35',.41*max(0,v-.42))
                paint=m.tex('sweep_'+str(j),48,140,sweep)
                offset=rotate((-side*.126,0,-d*.5),box['r'])
                p=tuple(a+b for a,b in zip(box['c'],offset))
                m.box('Fringe',p,(w+.289,box['s'][1]-.008,.027),blank(m),rot=box['r'],faces={'north':paint})
    for s in (-1,1):
        name='SideL' if s==1 else 'SideR'
        m.bone(name,'Head',(s*3.2,36.8,-2.7))
        m.box(name,(s*2.911,36.145,-.106),(.789,4.546,4.576),H1,rot=(0,0,s*1.82))
        for j in range(6):
            z=-1.985+.816*j
            c=(H2,H1,H2,H1,H2,H1)[j]
            tex=comb(m,'temple'+str(s)+'_'+str(j),c,shine=.156,radius=.062 if j<3 else 0,glint=.53)
            beam(m,name,(s*(2.858-.021*(j-2.45)**2),38.468-.095*abs(j-2.46),z-.011),
                 (s*(3.283-.034*(j-2.45)**2),33.938+.159*cos(j*1.32),z-.379),
                 .822,1.089,c,twist=-s*(j-2.6)*3.56,faces={('east' if s>0 else 'west'):tex})
        main=comb(m,'side_fall_'+str(s),H2,19,123,radius=0,light=.12)
        beam(m,name,(s*2.727,33.548,-2.517),(s*2.543,26.019,-2.581),.848,.591,H1,
             twist=4*s,faces={'north':main,'east' if s>0 else 'west':H1})
        beam(m,name,(s*2.716,33.649,-2.329),(s*2.634,26.048,-2.635),.429,.468,H0,
             twist=5*s,faces={'north':H2})
def rear(m,v):
    half=3.707
    # Continue both sideburns behind the ears. The skin of the cubic head
    # should not show through as a rectangular cut-out below the hair band.
    for s in (-1,1):
        x=2.918
        yy=32.94
        name='SideL' if s==1 else 'SideR'
        m.box(name,(s*x,yy,1.475),(.579,3.771,4.015),H0,rot=(-2,0,0))
        m.box(name,(s*(x+.013),yy+1.563,-2.462),(.419,2.361,1.028),H1,rot=(-1.0,0,-s*.86))
    m.box('BackHair',(0,35.42,2.67),(half*1.9,5.657,1.485),H0)
    m.box('BackHair',(0,35.258,3.297),(5.811,5.65,1.066),H1)
    m.box('BackHair',(0,28.598,3.504),(5.736,11.343,1.463),H0,rot=(-7.6,0,0))
    # Layered hair curtain widening around the back of the shoulders, split tips.
    n=11
    for j in range(n):
        k=2*j/(n-1)-1
        f=abs(k)
        ident='RearLock_%02d'%(j+1)
        x=k*(half-.46)
        z=3.72-f*f*1.6
        a=(x,37.597-.51*f,z-.12)
        b=(x*1.06,32.827+.14*cos(j*2),z+.18)
        c=(x*1.29,27.634+.306*sin(j),z+1.22)
        d=(x*1.55,20.76-.543*f+.679*cos(j*2.41),
           z+2.719+.32*cos(j*2.028))
        width=.961
        thick=.776
        pigment=[H1,H0,H1,H2,H1,H0,H2][j%7]
        if j%3==0:pigment=H2
        m.bone(ident,'BackHair',a)
        tex=strand_map(m,'hairRear'+str(j),H2 if pigment==H0 else pigment,.237,False,j)
        bot=strand_map(m,'tail'+str(j),pigment,.32,True,j)
        def span(p1,p2,w,t,pat,col,name=ident):
            aa=(p1[0],p1[1]+.054,p1[2])
            bb=(p2[0],p2[1]-.062,p2[2])
            beam(m,name,aa,bb,w,t,col,twist=k*28,faces={'south':pat})
        span(a,b,width,thick,tex,H1 if pigment==H0 else pigment)
        span(b,c,width*1.029,thick,bot,pigment)
        span(c,d,width*.948,thick*.95,bot,pigment)
        span((c[0]-.21,c[1]+1.609,c[2]+.167),(d[0]-.155,d[1]-.518,d[2]+.159),
             .329,.555,bot,H1 if j%2 else H0)
    for s in (-1,1):
        name='OuterLeft' if s==1 else 'OuterRight'
        m.bone(name,'BackHair',(s*3.415,34.817,1.285))
        strand=H2
        beam(m,name,(s*(half-.817),34.703,1.725),(s*(half-.33),31.075,1.914),1.326,1.761,H1,twist=8*s)
        beam(m,name,(s*(half-.33),31.214,1.914),(s*(half+.46),25.552,2.699),1.188,1.424,H0,twist=8*s)
        beam(m,name,(s*(half+.46),25.654,2.699),(s*(half+1.691),19.903,3.75),.889,1.152,strand,twist=8*s)
        beam(m,name,(s*3.74,33.414,1.485),(s*4.118,27.776,1.953),.615,.823,H1,twist=29*s)
        beam(m,name,(s*4.118,27.879,1.953),(s*5.381,21.268,3.634),.54,.735,H2,twist=29*s)
        beam(m,name,(s*4.521,27.877,1.954),(s*5.344,22.234,3.624),.236,.467,H1)


def ornament(m,v):
    # The hairpiece has its own angled metal mounts. Wings are double sided,
    # with an opaque inset, separate physical borders, and painted enamel.
    X,Y,Z=-4.481,38.047,-1.476
    yaw,roll=49.3,-10.3
    g='ButterflyPin'
    neck='Fascinator'
    tails='HeadRibbonTails'
    pearls='HeadPearlDrops'
    m.bone(neck,'Head',(X,Y,Z))
    m.bone(g,neck,(X,Y,Z))
    m.bone(tails,neck,(X,Y-.33,Z))
    m.bone(pearls,neck,(X,Y-.26,Z))
    blue='#161631'
    black='#100f23'
    shell='#272849'
    def loc(x,y,z):
        p=rotate((x,y,z),(0,0,roll))
        q=rotate(p,(0,yaw,0))
        return tuple(v+w for v,w in zip((X,Y,Z),q))
    def place(bone,x,y,z,w,h,d,col,angle=0,faces=None):
        m.box(bone,loc(x,y,z),(w,h,d),col,rot=tilted(yaw,roll+angle),faces=faces)
    # A small knot of hair around the clip, bridging the brim and temple.
    beam(m,neck,(X-.054,Y-.038,Z+.029),(-2.652,38.314,-.887),.486,.544,blue)
    m.box(neck,(-3.495,37.608,-.727),(.847,1.672,1.443),H1,rot=(-.3,4,-17),
          faces={'west':H2,'down':H0})
    m.box(neck,(-3.416,38.080,-.608),(1.111,1.108,1.427),H1,rot=(-2.39,14,33),
          faces={'west':H2,'up':H2})
    # Pillbox hat, sloping back onto the crown.
    anchor=(-2.625,39.631,-1.124)
    ang=(-8.9,1.25,29.05)
    def layer(y,w,h,d,c,top):
        off=rotate((0,y,0),ang)
        m.box(neck,tuple(a+b for a,b in zip(anchor,off)),(w,h,d),c,rot=ang,
              faces={'up':top,'west':'#191932','east':'#232441'})
    layer(-.069,2.186,.775,2.313,'#242548','#4a4a84')
    layer(.381,2.211,.133,2.340,'#31325b','#3f4076')
    layer(.452,2.196,.029,2.329,'#545596','#41447d')
    # Shape in local planar coordinates. The navy rim is real geometry.
    fore=[(.024,.015),(1.010,.354),(1.172,1.571),(.391,1.315),(.128,.889)]
    hind=[(.025,-.023),(.604,-.041),(.904,-.256),(.964,-.973),(.504,-.851),(.078,-.341)]
    def polydist(x,y,pts):
        # inward distance to a convex polygon, independent of winding
        ccw=1 if ((pts[1][0]-pts[0][0])*(pts[2][1]-pts[0][1])-(pts[1][1]-pts[0][1])*(pts[2][0]-pts[0][0]))>0 else -1
        return min(ccw*((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/
            sqrt((b[0]-a[0])**2+(b[1]-a[1])**2) for a,b in zip(pts,pts[1:]+pts[:1]))
    for s in (-1,1):
        for k,pts in enumerate((fore,hind)):
            W,H=(1.25,1.686) if k==0 else (1.055,1.108)
            mid=.804 if k==0 else -.507
            depth=(-.014 if k==0 else .027)+s*.0026
            # Metal inset, two enamel shells and beveled edge strips.
            if k==0:
                place(g,s*.627,.817,depth,.654,1.048,.182,black,-s*15)
            else:
                place(g,s*.521,-.452,depth,.398,.648,.171,black,s*42)
            for j,(a,b) in enumerate(zip(pts,pts[1:]+pts[:1])):
                cx=s*(a[0]+b[0])*.5
                cy=(a[1]+b[1])*.5
                dx=s*(b[0]-a[0]);dy=b[1]-a[1]
                length=sqrt(dx*dx+dy*dy)
                place(g,cx,cy,depth+.0015*j,.096 if k==0 else .093,length+.05,.202-j*.001,
                      '#1c1b33' if j%3==1 else black,degrees(atan2(dx,-dy)))
            def enamel(i,j):
                u=(i+.5)/68
                if s<0:u=1-u
                x=W*u
                y=mid+H*(.5-(j+.5)/82)
                border=polydist(x,y,pts)
                if border<.025:return '#00000000'
                if border<(.119 if k==0 else .114):return '#131224'
                if k==0:
                    vein=.176+.822*x-.294*x*x
                    if abs(y-vein)<.057:return '#111126'
                    if y<vein:return mix('#0871bf','#17daff',x-.117)
                    if border<.133:return '#67e4ff'
                    return mix('#009ae4','#36f8ff',(y-.576)*.95+.225*x)
                if y>-.132-.449*x:return '#008ccd'
                return mix('#006dc7','#18dfff',1.045*x)
            tile=m.tex('forewing_'+str(s) if k==0 else 'hindwing_'+str(s),68,82,enamel)
            reverse=m.tex(('fore' if k==0 else 'hind')+'wing_back_'+str(s),68,82,lambda i,j:enamel(67-i,j))
            place(g,s*(W*.5+.003 if k==0 else W*.5-.006),mid+s*.0011,depth,W,H,.231,blank(m),faces={'north':tile,'south':reverse})
    place(g,0,.005,-.069,.133,.745,.212,black,-4)
    place(g,0,-.175,-.173,.102,.238,.073,'#074075',-4)
    # Separate tails, each with its own longitudinal woven stripes.
    silk='#fff9f0'
    def ribbon(p,q,z,w,dark,offsets,gleam=False):
        cx=(p[0]+q[0])*.5;cy=(p[1]+q[1])*.5
        dx=q[0]-p[0];dy=q[1]-p[1]
        length=sqrt(dx*dx+dy*dy)
        a=atan2(dx,-dy)
        place(tails,cx,cy,z,w,length,.141,dark,degrees(a),faces={'east':'#313159','west':'#17162c'})
        place(tails,q[0]-.038,q[1]+.013,z+.005,w*.937,.174,.163,dark,
              degrees(a)+(24 if gleam else 15))
        for i,(pos,wide) in enumerate(offsets):
            place(tails,cx+cos(a)*pos,cy+sin(a)*pos,z-.071-.0015*i,
                 wide,length-.241,.045,'#e7e6f8' if gleam else silk,degrees(a))
    ribbon((-.005,-.469),(-1.595,-3.114),.227,.753,'#262644',[(.083,.247),(-.251,.052)])
    ribbon((-.040,-.511),(-.833,-4.322),.160,.713,'#272747',[(-.059,.253)])
    ribbon((-.022,-.323),(-.041,-4.793),-.029,.819,'#19192c',[(-.044,.313)],True)
    ribbon((.091,-.377),(.752,-2.898),-.134,.745,'#242341',[(.038,.268)])
    # Alternating shades around the tiny polished cube beads.
    for sign in (-1,1):
        a=loc(.042,-.245,-.192)
        e=loc(-.337 if sign<0 else .665,-1.973 if sign<0 else -2.087,-.428 if sign<0 else -.403)
        beam(m,pearls,a,e,.075,.071,'#cfaa76')
        for j in range(5):
            t=j/4 if sign<0 else (j+.17)/4.17
            q=tuple((1-t)*a[i]+t*e[i] for i in range(3))
            size=(.225,.266,.313,.327,.351)[j]
            if sign<0 and j==0:size=.186
            m.box(pearls,q,(size,size*.925,size),'#fff6e7',rot=(12,17+j*6,sign*(23-j*2.1)),
                faces={'west':'#e6d4ba','down':'#ba9c76','up':'#fffdf7','east':'#e2c7a0'})
            if j>0:
                m.box(pearls,q,(size*.833,size*.988,size*.734),'#f6eadc',
                    rot=(21,14,sign*(16-j*1.2)),faces={'up':'#fffffa','down':'#d9b994'})
def crossbar(m,bone,a,b,h,d,c,finish=None,overlap=.072):
    """A cuboid whose local X spans a pair of knots on a curved strand."""
    dx,dy,dz=[b[j]-a[j] for j in range(3)]
    length=sqrt(dx*dx+dy*dy+dz*dz)
    p=atan2(-dz,dx);q=atan2(dy,sqrt(dx*dx+dz*dz))
    ax=atan2(sin(p)*sin(q),cos(p))
    ay=asin(pin(sin(p)*cos(q),-1,1))
    az=atan2(sin(q),cos(p)*cos(q))
    rot=tuple(map(degrees,(ax,ay,az)))
    m.box(bone,tuple((x+y)*.5 for x,y in zip(a,b)),(length+overlap,h,d),c,rot=rot,faces=finish)

def clasp(m,v):
    """The asymmetric pearl chain, bow and half-up locks visible on the supplied GLB."""
    yy=34.504
    zz=4.489
    m.bone('GatheredLocks','BackHair',(0,yy,zz-.57))
    m.bone('HairBow','GatheredLocks',(0,yy,zz))
    m.bone('HairChain','HairBow',(0,yy-.15,zz))
    dark='#101126'
    light='#f4f1f4'
    factor=.893
    for sign in [-1,1]:
        profile=[(3.554,34.856,-1.569),(3.774,34.371,.186),(3.74,33.951,1.57),
                 (3.234,33.893,2.625),(2.152,33.966,3.564),
                 (1.115,34.145,4.022),(.065,yy,zz-.395)]
        profile=[(sign*x,y,z) for x,y,z in profile]
        for j,(u,w) in enumerate(zip(profile,profile[1:])):
            crossbar(m,'GatheredLocks',u,w,.672,.594,H1,
                     {'up':H3,'down':H0,'south':H2},.124)
            # A second, narrower layer bends over the first.
            crossbar(m,'GatheredLocks',(u[0],u[1]-.326,u[2]),(w[0],w[1]-.31,w[2]),
                     .212,.471,H0,{'down':'#1b1b33'},.103)
        # The rear half-up style is swept into the clasp, with a faceted crown.
        for j,(start_x,tip_x,z0,z1) in enumerate([(1.210,.748,3.261,4.10),
                                                  (2.007,1.617,3.05,3.84),
                                                  (2.736,2.315,2.796,3.665)]):
            tint=(H2,H1,H2)[j]
            t=strand_map(m,'sweep_%d_%d'%(sign,j),tint,.375,False,2*j+1)
            beam(m,'GatheredLocks',(sign*start_x,38.072-.211*j,z0),
                 (sign*tip_x,34.591-.152*j,z1),.953,.577,tint,sign*(5+j*7),
                 faces={'south':tint if j>1 else t})
        for stripe in (-1,0,1):
            w0=.16*factor
            w1=1.92*factor
            s=stripe*factor
            dx=sign*w1
            a=(sign*w0,yy+s*.179,zz-.049-stripe*.017)
            b=(dx,yy+s*.424+.046,zz-.243-stripe*.017)
            crossbar(m,'HairBow',a,b,.373*factor,.356,dark,{'up':'#303052','south':'#20213e'},.047)
            # Three bright stripes continue the motif on the hair accessory and belt.
            a2=(a[0],a[1]+.002,zz+.14-stripe*.015)
            b2=(b[0]*.968,b[1]+.004,b[2]+.190+stripe*.004)
            crossbar(m,'HairBow',a2,b2,.104,.063,light,overlap=0)
        m.box('HairBow',(sign*1.784*factor,yy+.037,zz-.313),(.414,1.118*factor,.491),
              '#1d1d38',rot=(0,sign*5,1.21*sign))
    m.box('HairBow',(0,yy,zz-.170),(.582,.885,.826),'#16152d')
    m.box('HairBow',(0,yy,zz+.228),(.178,.844,.133),light,rot=(0,0,-2.4))
    guides=[(-4.427,37.568,-1.432),(-4.167,36.349,-.815),(-3.918,35.148,.33),
            (-3.947,34.066,1.736),(-3.839,33.618,2.755),(-3.304,33.39,3.676),(-2.923,33.209,4.063),
            (-1.897,33.328,4.413),(-1.046,33.698,4.541),(-.222,yy-.239,zz+.139)]
    # Uniform arc spacing along a cubic interpolant. The line under the beads is real geometry.
    l=[guides[0]]+guides+[guides[-1]]
    pts=[]
    for k in range(1,len(l)-2):
        for j in range(15):
            t=j/15
            def point(a,b,c,d):
                return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*b-3*c+d-a)))
            pts.append(tuple(point(*q) for q in zip(*l[k-1:k+3])))
    pts.append(guides[-1])
    lengths=[0.]
    for a,b in zip(pts,pts[1:]):
        lengths.append(lengths[-1]+sqrt(sum((x-y)**2 for x,y in zip(a,b))))
    count=36
    links=[pts[min(range(len(pts)),key=lambda j:abs(lengths[j]-t*lengths[-1]/count))] for t in range(count+1)]
    for i,a in enumerate(links):
        sz=(.162 if i%3 else .191)
        m.box('HairChain',a,(sz,sz,sz),'#e6d6b8',rot=(2,23+i*2.1,34),
              faces={'up':'#fffdec','down':'#ab8865','south':'#f0e8d9','west':'#fff9e8'})
        if i:
            crossbar(m,'HairChain',links[i-1],a,.043,.043,'#bba379',overlap=.018)

def build(m,v):
    face(m,v)
    bangs(m,v)
    rear(m,v)
    ornament(m,v)
    clasp(m,v)
