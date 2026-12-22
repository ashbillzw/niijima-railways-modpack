"""SS001 stage skirt and sash. Model-space dimensions are in sixteenths of a block."""
from math import sin, cos, radians, degrees, atan2, hypot, pi, sqrt, floor


def _lerp(a, b, t):
    return a+(b-a)*t


def _tone(hexcolor, s=1.0):
    rgb = tuple(int(hexcolor[i:i+2], 16) for i in (1, 3, 5))
    return '#' + ''.join(f'{int(min(255,max(0,z*s))+.5):02x}' for z in rgb)


def _blend(a, b, t):
    return '#' + ''.join(f'{int(_lerp(int(a[i:i+2],16),int(b[i:i+2],16),t)+.5):02x}' for i in (1,3,5))


def _ramp(stops, t):
    for (x,a),(y,b) in zip(stops,stops[1:]):
        if x <= t <= y:
            return _blend(a,b,(t-x)/(y-x))
    return stops[0][1] if t < 0 else stops[-1][1]


def _facet(section, n, i):
    """Tangent support of rounded-rectangle/ellipse and its neighbour intersections."""
    rx, rz, corner = section
    step = 2*pi/n
    def support(k):
        x, z = rx*sin(k*step), rz*cos(k*step)
        return _lerp(hypot(x,z),abs(x)+abs(z),corner)
    d = support(i)
    return (d,(d*cos(step)-support(i-1))/sin(step),(support(i+1)-d*cos(step))/sin(step))


def _local(theta, dist, y, u):
    a = radians(theta)
    return (dist*sin(a)+u*cos(a),y,-dist*cos(a)+u*sin(a))


class _WaistMontage:
    """Uniform accessory scale around the knot. Keep relief planes and mounts aligned."""
    def __init__(self,m,knot,factor):
        self.model=m
        self.knot=knot
        self.factor=factor

    def pos(self,p):
        return tuple(_lerp(a,b,self.factor) for a,b in zip(self.knot,p))

    def bone(self,n,p,center):
        self.model.bone(n,p,self.pos(center))

    def box(self,n,center,size,col,**options):
        self.model.box(n,self.pos(center),tuple(q*self.factor for q in size),col,**options)

class _Dress:
    lace = '#12122c'
    sash = '#1b1b3b'
    silk = '#fff9f4'
    turquoise = '#13d0ed'
    def __init__(self, m, v):
        self.m = m
        self.texcache = {}
        self.v = v
        self.x,self.z,self.y,self.h=2.80,1.95,23.45,1.612
        self.upper=22.86
        self.waist=(2.446,1.668,.38)
        self.flounce=(5.497,4.177,.044)
        self.break_y=17.487
        self.lower=20.42
        self.core=(3.17,2.10,.19)
        self.hem=(7.752,5.366,.026)
        self.base=12.992
        self.side_n=14

    def tex(self, key,w,h,shader):
        if key not in self.texcache:
            self.texcache[key]=self.m.tex(f'SS00{self.v}_cloth_'+key,w,h,shader)
        return self.texcache[key]

    def edge(self,upper,variant,u):
        peak=(.465,.216,.497)[variant] if upper else (.526,.607,.439)[variant]
        q=abs(u-peak)/(peak if u<peak else 1-peak)
        # Round off the point without a detached single-texel spike.
        q=max(0.,(q-.022)/.978)
        c=sqrt(max(0,1-(1-q)**2.13))
        return (.473 if upper else .584)+(.225 if upper else .16)*(.65*c+.35*q*(2-q))

    def panel_tex(self,kind,index,variant,top,bot,start,end,reverse=False):
        """One tapered satin pleat, cut to the adjacent tangent on both faces.

        The cusps of the border lie *inside* each fold. Outer ends run down
        into the same valley regardless of their neighbouring pleat width.
        """
        upper=kind=='Top'
        w,h=((86,152) if index in (-1,0) else
             (47,102) if index in (-2,2) else (19,57))
        if reverse:
            w,h=(19,43) if index in (-1,0) else (13,33)
        key=f'Petal{int(upper)}_{index}_{int(reverse)}'
        stops=(((0,'#1c166c'),(.125,'#2b2391'),(.30,'#2e289b'),
                (.414,'#313eae'),(.516,'#2a61d2'),(.581,'#2686e4'),
                (.659,'#32b9ff'),(.74,'#6edfff'),(1,'#87ebff')) if upper else
               ((0,'#101039'),(.235,'#19144f'),(.322,'#211c6e'),
                (.391,'#26258c'),(.475,'#2d34a7'),(.542,'#344abe'),
                (.62,'#276fde'),(.706,'#2baaf9'),(.811,'#5bd5ff'),(1,'#76e4ff')))
        def sample(i,j):
            v=(j+.5)/h
            t1=(i+.5)/w
            x=_lerp(start,end,1-t1 if reverse else t1)
            l=_lerp(top[1],bot[1],v)
            r=_lerp(top[2],bot[2],v)
            margin=(.01+(end-start)*.15/w) if reverse else (.02+(end-start)*.406/w)
            if x<l-margin or x>r+margin:
                return '#00000000'
            u=max(.0,min(1.,(x-l)/(r-l)))
            t=v
            if reverse:
                return '#00000000' if t>self.edge(upper,variant,u)+.127 else '#141332' if t>self.edge(upper,variant,u) else '#242676'
            heart=self.edge(upper,variant,u)
            gap=t-heart
            if gap>=0:
                if gap>.172:
                    return '#00000000'
                for k in range(8):
                    cx=(k+.5)/8
                    cy=self.edge(upper,variant,cx)+.044
                    if abs(u-cx)<.036 and abs(t-cy)<.014 and .022<gap<.067:
                        return '#3452a3'
                for k in range(5):
                    cx=(k+.5)/5
                    cy=self.edge(upper,variant,cx)+.121
                    if abs(u-cx)<.055 and abs(t-cy)<.034 and .071<gap<.16:
                        return '#3f428c'
                return '#11142c' if gap<.021 else '#14152f' if gap<.169 else '#101129'
            sweep=abs(u-.47)
            colour=_ramp(stops,t-.011*sweep)
            ridge=(.465,.216,.497)[variant] if upper else (.526,.607,.439)[variant]
            dx=u-ridge
            wisp=.98+.051*cos(u*6.28)
            # Inner folds run between the clipped panels and the lace.
            if -.071<dx<.0:wisp*=.672-.289*dx
            if .007<dx<.048:wisp*=1.106
            if u<.314:wisp*=.889+.32*u
            if .765<u<.873:wisp*=.809+.871*(u-.765)
            if .868<u<.907:wisp*=1.046
            if dx<.0:
                wisp+=.138*max(.0,1-abs(dx)/.41)
            else:
                wisp*=.853+.136*min(1,abs(dx)/.28)
            if u<.046:wisp*=1.05
            if u>.957:wisp*=.90
            if not upper and t<.493:
                wisp*=.78+.22*max(0,t-.24)/.253
            return _tone(colour,wisp*(1.0,.935,1.019)[variant])
        return self.tex(key,w,h,sample)

    def _link_tile(self):
        def fill(x,y):
            if 3<=x<=8 and 2<=y<=8 and not (x in (3,8) and y in (2,8)):
                return '#36458d' if y<7 else '#2e3979'
            if x<=1 or x>=10:
                return '#10132d'
            return '#161733'
        return self.tex('LacePin',12,12,fill)

    def _constellation(self,sy,ey):
        """Starlit godet under the ribbon. One continuous patterned face
        spans the opening, supported from behind by the pleated lining.
        """
        a=16.5
        d0,d1=(1.555,4.991)
        l0,l1=(.079,-1.344)
        r0,r1=(2.177,4.189)
        w,h=(149,237)
        stars=[
            (.634,.552,1.069,'#a5e9ff'),(.852,.552,.69,'#a39dff'),
            (.422,.659,.528,'#c689ff'),(.777,.718,.76,'#d69ffa'),
            (.631,.762,1.115,'#99daff'),(.302,.808,.951,'#b491ff'),
            (.546,.897,.49,'#b8ccff'),(.694,.883,.37,'#deb8ff'),
            (.451,.803,.17,'#ded6ff'),(.368,.526,.35,'#97a6fd'),
            (.424,.799,.28,'#d5cbff'),(.693,.603,.17,'#c093ff'),
            (.56,.699,.20,'#8ab6ff'),(.323,.685,.20,'#ecbcff'),
            (.849,.795,.17,'#d8cfff'),(.845,.648,.28,'#8f83ff')
        ]
        start,end=min(l0,l1)-.038,max(r0,r1)+.038
        marks=[]
        for u,t,size,tint in stars:
            xx=_lerp(_lerp(l0,l1,t),_lerp(r0,r1,t),u)
            marks.append((round((xx-start)*w/(end-start)),round(t*h),size,tint))
        def sky(i,j):
            t=(j+.5)/h
            l,r=_lerp(l0,l1,t),_lerp(r0,r1,t)
            x=_lerp(start,end,(i+.5)/w)
            u=(x-l)/(r-l)
            if u<0 or u>1:
                return '#00000000'
            fold=u*(5.52)
            frac=fold-floor(fold)
            shadow=(.82,1.017,.844,1.092,.798,1.033)[int(fold)]
            shade=.97+.10*cos((frac-.32)*5.0)
            if frac<.045:
                shade*=1.10
            elif frac>.953:
                shade*=.74
            c=_ramp(((0,'#161439'),(.52,'#28245b'),(.741,'#4b4182'),
                     (.88,'#423b7b'),(.965,'#2e2955'),(1,'#151327')),t)
            c=_tone(c,shade*shadow)
            for rx,ry,radius,colour in marks:
                dx,dy=abs(i-rx),abs(j-ry)
                if dx>17*radius or dy>18*radius:
                    continue
                d=hypot(dx,dy)/radius
                if d<16:
                    c=_blend(c,'#8055ff',.615*max(0,1-d/16)**1.79)
                if d<6:
                    c=_blend(c,colour,.89*max(0,1-d/6)**1.17)
                rays=(sqrt(dx/(9.37*radius))+sqrt(dy/(12.99*radius)))**2
                if rays<1.03:
                    white='#fffcff'
                    return white if rays<.22 else _blend(white,colour,min(1.,1.3*(rays-.22)))
            if ((i*37+j*31+i*j*11+13)%1009==37):
                return '#9d98d8'
            return c
        fabric=self.tex('starlight',w,h,sky)
        clear=self.tex('cut',1,1,lambda i,j:'#00000000')
        self._plate('StarGore',a,sy,ey,(d0,l0,r0),(d1,l1,r1),.143,'#1d1941',
                    {'north':fabric,'south':clear,'east':clear,'west':clear,'down':clear,'up':clear})

    def _plate(self,bone,angle,top,bottom,up,down,thick,c,faces):
        d0,left0,right0=up
        d1,left1,right1=down
        alpha=degrees(atan2(d1-d0,top-bottom))
        left=min(left0,left1)-.038
        right=max(right0,right1)+.038
        center=_local(angle,(d0+d1)*.5,(top+bottom)*.5,(left+right)*.5)
        length=hypot(d1-d0,top-bottom)
        self.m.box(bone,center,(right-left,length,thick),c,rot=(alpha,-angle,0),faces=faces)

    def _outer(self,upper):
        m=self.m
        n=self.side_n
        kind='Top' if upper else 'Lower'
        if upper:
            root,tip=self.waist,self.flounce
            sy,ey=self.upper,self.break_y
        else:
            root,tip=self.core,self.hem
            sy,ey=self.lower,self.base+(.27)
        bone='Petals'+kind
        m.bone(bone,'StageSkirt',(0,sy,0))
        facing=bone+'Facing'
        m.bone(facing,bone,(0,_lerp(sy,ey,.745),0))
        clear=self.tex('cut',1,1,lambda x,y:'#00000000')
        for i in range(-n//2+1,n//2+1):
            if i==1:
                continue
            # Offset the seam by half a pleat so the front reads as broad,
            # distinct drapes, leaving one panel of starry midnight taffeta.
            index=i-.5
            a=360*index/n
            top=_facet(root,n,index)
            bot=_facet(tip,n,index)
            if i==0:
                sin_a=sin(radians(a))
                cos_a=cos(radians(a))
                x1,x2=((1.03,.529)) if upper else ((.641,.131))
                top=top[:2]+((x1-top[0]*sin_a)/cos_a,)
                bot=bot[:2]+((x2-bot[0]*sin_a)/cos_a,)
            if i==2:
                trim=.96
                bot=bot[0],bot[1]+trim,bot[2]
                top=top[0],top[1]+.26*trim,top[2]
            shade=(0 if i==0 else 1 if i==-1 else 2 if i==-2 else (i+2*int(upper))%3)
            # A small lateral shift at the waist follows the turned torso.
            ca,sa=cos(radians(a)),sin(radians(a))
            shift=(.483) if upper else .223
            top=(top[0]+sa*shift,top[1]+ca*shift,top[2]+ca*shift)
            start=min(top[1],bot[1])-.038
            end=max(top[2],bot[2])+.038
            front=self.panel_tex(kind,i,shade,top,bot,start,end)
            back=self.panel_tex(kind,i,shade,top,bot,start,end,reverse=True)
            end_y=ey
            self._plate(bone,a,sy,end_y,top,bot,.102,self.lace,
                        {'north':front,'south':back,'up':clear,
                         'west':clear,'east':clear,'down':clear})
            # Offset the return of the cut hem toward the inside so the individual
            # risers remain visible on a turn without protruding through the print.
            # The folded binding has real thickness. On each short section
            # its tile follows the local edge of the navy material. The lower
            # course alternates high and low folds instead of a flat ring.
            angle=atan2(bot[0]-top[0],sy-ey)
            length=hypot(bot[0]-top[0],sy-ey)
            tile=self._link_tile()
            nominal=bot[2]-bot[1]
            count=(5) if nominal>2.6 else (4) if nominal>1.49 else 2
            for k in range(count):
                u=(k+.5)/count
                heart=self.edge(upper,shade,u)
                h=(.127 if upper else .125)+(.008 if k%3==0 else .0)
                center_t=heart+(.134 if upper else .130)
                lift=(.042 if upper else .034)+(.006 if k%2 else 0.)
                d=_lerp(top[0],bot[0],center_t)+lift/cos(angle)
                l=_lerp(top[1],bot[1],center_t)
                r=_lerp(top[2],bot[2],center_t)
                ctr=_local(a,d,_lerp(sy,ey,center_t),_lerp(l,r,u))
                w=(r-l)*1.088/count
                m.box(facing,ctr,(w,h*length,.169 if upper else .153),self.lace,
                      rot=(degrees(angle),-a,0),faces={'north':tile})

    def _lining(self):
        # The deep-pleated starlit organza is physically set inward from both
        # flounces. Its opaque hem and petticoat ensure coverage from below.
        m=self.m
        name='StarGore'
        n=32
        sy=self.upper+.13
        ey=self.base+(.648)
        root=(self.x-1.045,self.z-.901,.099)
        tip=(self.hem[0]-.794,self.hem[1]-(.976),.016)
        m.bone(name,'StageSkirt',(0,sy,0))
        m.bone('Petticoat','StageSkirt',(0,ey+.67,0))
        self._constellation(sy,ey+.454)
        for i in range(-n//2,n//2):
            angle=360*i/n
            top=_facet(root,n,i)
            bottom=_facet(tip,n,i)
            # Push the lining inward at the waist and fit the same tapered
            # profile as the bodice. Only the opening carries stars.
            wa=(.557)
            sp,cp=sin(radians(angle)),cos(radians(angle))
            top=(top[0]+wa*sp,top[1]+wa*cp,top[2]+wa*cp)
            visible = 0<=i<=(6)
            if visible:
                adjusted=bottom[0]-(.829 if 1<=i<=5 else .325),bottom[1],bottom[2]
                cap=top[0]-(.611 if 1<=i<=5 else .211),top[1],top[2]
                self._plate(name,angle,sy,ey,cap,adjusted,.148 if i%2 else .173,
                            '#23204e' if i%2 else '#1c1841',None)
            else:
                # Three progressively wider inner courses. Their corners are
                # deliberately beneath the upper layers even in profile.
                mt=tuple(_lerp(a,b,.253) for a,b in zip(top,bottom))
                mid=tuple(_lerp(a,b,.655) for a,b in zip(top,bottom))
                mt=(mt[0]-.155,mt[1],mt[2])
                mid=(mid[0]-.201,mid[1],mid[2])
                ty=_lerp(sy,ey,.253)
                my=_lerp(sy,ey,.655)
                self._plate(name,angle,sy,ty,top,mt,.14,'#242573',None)
                self._plate(name,angle,ty,my,mt,mid,.15,'#242471',None)
                self._plate(name,angle,my,ey,mid,bottom,.16,'#161434' if i%2 else '#201d4b',None)
            # Individual short box pleats along the hem.
            d,l,r=bottom
            c=('#14142f','#11112a','#1c1b43','#13132e')[i%4]
            ya=ey+.339-(.239 if i%2 else 0)
            m.box('Petticoat',_local(angle,d+.019,ya,(l+r)/2),
                  (r-l+.036,.881,.514),c,rot=(22,-angle,0))
        # Filled underside formed by shallow overlapping stepped panels.
        # Intersect the inner surface at the lower course, stopping inside the lace.
        for k in range(6):
            frac=(k+1)/6
            ex=(tip[0]-.35)*sqrt(max(0,1-(.95*(k+.5)/6)**2))
            ez=(tip[1]-.30)*frac
            m.box('Petticoat',(0,ey+.43+.04*k,0),(2*ex,.27,2*ez),'#13132d' if k%2 else '#181938')

    def _belt(self):
        m=self.m
        x,z,y,h=self.x,self.z,self.y,self.h
        m.bone('StripedSash','Body',(0,y,0))
        c='StripedSash'
        cycles=3
        size=40
        def weave(i,j):
            p=(j+.5)/size
            f=(i+.5)/18
            shadow=1-.082*abs(2*f-1)
            d=min(abs(p-k/(cycles+1)) for k in range(1,cycles+1))
            if d<(.062):
                return _tone(self.silk,shadow*.968)
            if p<.050 or p>.955:
                return '#101025'
            return _tone('#292948',shadow)
        tex=self.tex('sash',18,size,weave)
        cx=.61
        x-=.132
        z-=.025
        # A soft octagonal profile at the hips and a small rim along the sash.
        # Side chamfers keep the back corner away from the upper arm.
        profile=((x-.354,-z),(-x+.354,-z),(-x,-z+.423),(-x,z-.423),
                 (-x+.354,z),(x-.354,z),(x,z-.423),(x,-z+.423))
        for j,((ax,az),(bx,bz)) in enumerate(zip(profile,profile[1:]+profile[:1])):
            dx,dz=ax-bx,az-bz
            ang=-degrees(atan2(dz,dx))
            m.box(c,(cx+(ax+bx)/2,y,(az+bz)/2),
                  (hypot(dx,dz)+.053,h+.007*(j%2),.163),self.sash,rot=(0,ang,0),
                  faces={'north':tex,'south':tex})
        m.box(c,(cx,y-.028,0),(2*x-1.019,h-.071,2*z-.856),self.sash)
        # A discrete enamel clasp over the rear join.
        m.box(c,(cx,y,z+.056),(.81,h*.88,.196),'#0d1028')
        m.box(c,(cx,y,z+.17),(.49,h*.59,.10),'#3a427c')
        m.box(c,(cx,y,z+.241),(.33,.33,.095),'#2cc0df',rot=(0,0,45))
        for s in (-1,1):
            m.box(c,(cx+s*.33,y+.19,z+.178),(.091,.091,.113),'#efdece')

    def _bow(self):
        x=2.145
        y=self.y+(-.291)
        scale=1.223
        z=-self.z-.502*scale
        m=self.accessory=_WaistMontage(self.m,(x,y,z),scale)
        c='RibbonKnot'
        m.bone(c,'StripedSash',(x,y,z))
        m.bone('RibbonTails',c,(x,y-.53,z+.08))
        def _stripe_tex(s, vertical, warm):
            width,height=(66,84)
            if vertical:
                height=97
            def stripes(ix,iy):
                u=(ix+.5)/width
                t=(iy+.5)/height
                # The woven satin stripe turns from horizontal loops to vertical tails.
                line=u if vertical else t
                if not vertical:
                    over=1-u if s>0 else u
                    line=(line-.5)/(1-(.26)*over)+.5+.01*cos(u*2*pi)
                    if (line<.002 or line>.998):return '#00000000'
                else:
                    slope=(.132) if s<0 else (.117)
                    end=.989-slope*(1-u if s<0 else u)
                    if t>end:return '#00000000'
                    if t>end-(.018):return '#17152c'
                white=(min(abs(line-.263),abs(line-.683))<.115 if vertical else
                       min(abs(line-.292),abs(line-.705))<(.093))
                ref=self.silk if white else ('#29294f' if warm else '#222244')
                if vertical:
                    tone=.86+.151*(1-abs(1-2*u))+.048*sin(t*pi)
                    if u<.05 or u>.95:
                        tone*=.72
                    if t<.24:
                        tone*=.87
                else:
                    tone=.87+.18*cos(2.8*(u-.5))
                    if t<.07 or t>.935:
                        tone*=.73
                return _tone(ref,tone)
            return self.tex(f'Weave{s}_{int(vertical)}_{int(warm)}',width,height,stripes)
        for s in (-1,1):
            topx=x+s*.26
            topy=y-.57
            topz=z+.109
            alpha=(23 if s<0 else 14)
            spread=(-17.13 if s<0 else 24.4)
            run=(3.271 if s<0 else 3.208)
            w=1.383
            ca=cos(radians(alpha))
            sa=sin(radians(alpha))
            lx,ly=sin(radians(spread)),cos(radians(spread))
            cen=(topx+lx*ca*run/2,topy-ly*ca*run/2,topz-sa*run/2)
            tailtex=_stripe_tex(s,True,False)
            m.box('RibbonTails',cen,(w,run,.21),'#00000000',
                  rot=(alpha,0,spread),faces={'north':tailtex,'south':tailtex})
            m.box('RibbonTails',(cen[0]+.014*s,cen[1]+.182,cen[2]+.104),
                  (w-.054,run-.904,.141),'#151632',rot=(alpha,0,spread))
            # Folded loop panels turn out from a narrow waist. The dark
            # reverse is recessed and the outer fold is left fully visible.
            span=1.254
            tilt=4.21
            loop=_stripe_tex(s,False,True)
            m.box(c,(x+s*.717,y+.056,z+.116),
                  (1.164,1.191,.421),'#15152c',rot=(0,-s*11,s*5))
            for k in range(3):
                m.box(c,(x+s*(.324+.342*k),y+.017*k,z-.089-.035*k),
                      (.474,1.144+.192*k,.222),'#131530',rot=(0,s*(13-8*k),s*3.5))
            bend=-s*5.4
            m.box(c,(x+s*.769,y+.044,z-.218),
                  (1.344,1.942,.288),'#00000000',
                  rot=(0,s*5.236,bend),faces={'north':loop,'south':loop})
            m.box(c,(x+s*1.372,y+.009,z-.161),
                  (.153,1.819,.236),'#28284a',rot=(0,-s*8.9,bend),
                  faces={'north':loop,'east' if s>0 else 'west':loop})
        m.box(c,(x,y,z-.19),(.84,1.25,.61),self.sash)
        self._cameo(c,x,y+.10,z-.54)

    def _cameo(self,parent,x,y,z):
        c='ButterflyCameo'
        m=self.accessory
        m.bone(c,parent,(x,y,z))
        # The central pin ties the enamel settings and the hanging strings
        # through the folded knot, rather than leaving stamped pieces afloat.
        m.box(c,(x,y+.019,z-.052),(.286,.925,.363),'#101027')
        for s in (-1,1):
            # The upper inlays and the two lower lobes meet at a tiny
            # metal spine. The veins are separate from the navy border.
            for upper in (False,True):
                w,h=(.759,.902) if upper else (.623,.468)
                u=x+(.342 if upper else .278)*s
                t=y+(.412 if upper else -.116)
                def wing(ix,iy):
                    r=(ix+.5)/56
                    r=r if s>0 else 1-r
                    v=(iy+.5)/64
                    if not upper:v=1-v
                    left=.039+.185*(1-v)**2
                    right=1.067-.27*v*v
                    peak=.421-.399*r+.361*(1-r)**3
                    low=1.086-.201*r-.124*r**3
                    edge=min(r-left,right-r,v-peak,low-v)
                    if edge<0:return '#00000000'
                    if edge<.089 or r<.125:return '#101127'
                    line=.969-.651*r+.206*r*r
                    if abs(v-line)<(.037 if upper else .052):return '#131528'
                    if v>line:return _blend('#0283c0','#11d8f5',min(1.,r*1.09))
                    if edge<.121:return '#51e5ff'
                    if r+v*.77>1.14:return '#0aaed6'
                    return _blend('#0789cc','#28e7f6',min(1.,r*1.23))
                front=self.tex(f'enamel_{s}_{int(upper)}',56,64,wing)
                m.box(c,(u,t+s*.003,z-.188-(.079 if upper else 0)+s*.0121),(w,h,.143),
                      '#00000000',faces={'north':front})
                angle=(51 if upper else -19)*s
                m.box(c,(u-.033*s,t-.051,z-.144+s*.018),(.591 if upper else .411,.231,.125),
                      '#0e1022',rot=(0,0,angle))
            m.box(c,(x+s*.113,y+.163,z-.223+s*.014),(.052,.471,.073),'#141332',rot=(0,0,-s*27))
        m.box(c,(x,y+.124,z-.254),(.119,.713,.15),'#0a0b20')
        for j,(w,col) in enumerate([(.732,'#0d0e26'),(.541,'#17657e'),(.433,'#fff5ef')]):
            m.box(c,(x,y-.399,z-.146-j*.094),(w,w,.144),col,rot=(0,0,45))
        m.box(c,(x-.076,y-.333,z-.412),(.191,.161,.063),'#fffdf6',rot=(0,0,45))
        beads='SashPearls'
        m.bone(beads,c,(x,y-.40,z-.01))
        def thread(start,end,thickness):
            dx,dy,dz=(b-a for a,b in zip(start,end))
            centre=tuple((a+b)*.5 for a,b in zip(start,end))
            rot=(degrees(atan2(dz,hypot(dx,dy))),0,degrees(atan2(-dx,dy)))
            m.box(beads,centre,(thickness,hypot(dx,dy,dz),thickness),'#ceaf91',rot=rot)
        pearls=[(.636,.661,.856,10),(.588,.458,.699,8)]
        for j,(radius,drop,height,count) in enumerate(pearls):
            prev=None
            for k in range(count+1):
                a=k*pi/count
                bx=x+radius*cos(a)
                by=y-height-drop*sin(a)
                bz=z+.036-.10*sin(a)-.135*j
                d=.152+.012*sin(a)
                m.box(beads,(bx,by,bz),(d,d,d),
                      ('#f9efd8','#fff9ee','#ebd8c5')[k%3],
                      rot=(21,24,-32+65*k/count))
                if prev is not None:
                    thread(prev,(bx,by,bz),.052)
                prev=(bx,by,bz)
                if k==0 or k==count:
                    thread((bx,by,bz),(x+.386*cos(a),y-.231,z+.399),.069)

    def build(self):
        self.m.bone('StageSkirt','DownBody',(0,self.upper,0))
        self._lining()
        self._outer(True)
        self._outer(False)
        self._belt()
        self._bow()


def build(m,v):
    """Add the selected SS001 skirt and all waist accessories to a YSM body."""
    _Dress(m,v).build()
