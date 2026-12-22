"""同一套版面生成纸面分镜、手机页和离线翻镜用图。图画仅作拍摄构图。"""
from pathlib import Path
import re, math
import fitz
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as col
P=Path(__file__).resolve().parent
OUT=P.parent
D=OUT.parent/'draft'
W,H=720,1944
FW,FH=648,364.5
for name,f in [('reg','msyh.ttc'),('bold','msyhbd.ttc'),('num','consolab.ttf'),('mono','consola.ttf')]:
    fm.registerFont(TTFont(name,'C:/Windows/Fonts/'+f,subfontIndex=0))
paper='#FFFCF6'; ink='#29242A'; taupe='#5A5351'; rose='#A32C52'; plum='#72263E'; hair='#D7CCBC'; warm='#FFE1A4'
types={'R':('实拍','#8B2C47','#F7DFDD'),'U':('纯 UI','#1F526F','#D7EBF3'),'S':('手绘动图','#764610','#FBE7B6'),'M':('游戏内动画','#175B51','#D5EADF')}
files={a:str(D/('print'+a+'.jpg') if a in 'ABC' else P/(a+'.jpg')) for a in 'ABCDEFG'}
def fontw(t,f,s):
    return fm.stringWidth(t,f,s)
def box(x,y,w,h,fill,border=None,l=1,r=0):
    if border:c.setStrokeColor(col(border));c.setLineWidth(l)
    if fill:c.setFillColor(col(fill))
    c.roundRect(x,-y-h,w,h,r,stroke=bool(border),fill=bool(fill))
def ln(x,y,X,Y,s,w=1):
    c.setStrokeColor(col(s));c.setLineWidth(w);c.line(x,-y,X,-Y)
def dot(x,y,r,f,b=None,w=1):
    if b:c.setStrokeColor(col(b));c.setLineWidth(w)
    if f:c.setFillColor(col(f))
    c.circle(x,-y,r,stroke=bool(b),fill=bool(f))
def poly(p,f,b=None,w=1):
    if b:c.setStrokeColor(col(b));c.setLineWidth(w)
    if f:c.setFillColor(col(f))
    z=c.beginPath();z.moveTo(p[0][0],-p[0][1])
    for x,y in p[1:]:z.lineTo(x,-y)
    z.close();c.drawPath(z,fill=bool(f),stroke=bool(b))
def txt(x,y,t,size=20,f='reg',color=ink,align='l',a=0):
    c.saveState();c.translate(x,-y);c.rotate(a)
    c.setFillColor(col(color));c.setFont(f,size)
    at={'l':0,'c':-.5,'r':-1}[align]*fontw(t,f,size)
    c.drawString(at,0,t);c.restoreState()
def cursor(x,y):
    pts=[(0,0),(1,29),(8,22),(15,35),(21,32),(14,19),(26,19)]
    poly([(x+u,y+v) for u,v in pts],'#FFFAEB','#0C121F',2)
def splitline(s,size,f,maxw):
    lines=[]
    for para in s.split('／／'):
        t=para.strip()
        while t:
            if fontw(t,f,size)<=maxw:lines.append(t);break
            k=1
            while k<len(t) and fontw(t[:k+1],f,size)<=maxw:k+=1
            while k>2 and (t[k] in '：？！。，、…）”」》】』' or t[k-1] in '《（「【“『' or (t[k-1].isascii() and t[k-1].isalnum() and t[k].isascii() and t[k].isalnum())): k-=1
            cand=[i+1 for i in range(k) if i>k*.48 and t[i] in '。！？、，」' and t[i+1] not in '」』”》']
            cand=[v for v in cand if fontw(t[v:],f,size)<maxw]
            if cand:k=cand[-1]
            if len(t)-k<3:k=max(3,k-4)
            lines.append(t[:k].strip());t=t[k:].strip()
    assert all(fontw(s,f,size)<=maxw+.25 for s in lines)
    return lines
def fit(s,f,size,width,n,minimum):
    while size>=minimum:
        lines=splitline(s,size,f,width)
        if len(lines)<=n:return lines,size
        size-=.5
    raise ValueError('文字超框 '+s)
def begin(file,w=W,h=H,title='新島鉃道 1.6 · 怎么下车'):
    global c
    c=canvas.Canvas(str(file),pagesize=(w,h),pageCompression=1)
    c.setAuthor('');c.setTitle(title)
def start(w=W,h=H):
    c.translate(0,h);c.setLineCap(1);c.setLineJoin(1);box(0,0,w,h,paper)
def clip(x,y,w,h):
    p=c.beginPath();p.rect(x,-y-h,w,h);c.clipPath(p,stroke=0,fill=0)
def disk(x,y,r,co):
    dot(x,y,r,'#10161D','#819398',1.3)
    for k in [.48,.60,.72,.84]:dot(x,y,r*k,None,'#465460',.85)
    dot(x,y,r*.34,co);dot(x,y,r*.08,paper)
def uibase():
    box(0,0,FW,FH,'#101F2D')
    for x in range(0,650,36):ln(x,0,x,FH,'#192F3F',.65)
    for y in range(2,366,36):ln(0,y,FW,y,'#192F3F',.65)
    for x in range(36,650,144):
        for y in range(38,365,144):
            ln(x-3,y,x+3,y,'#304655',1)
            ln(x,y-3,x,y+3,'#304655',1)
def panel(x,y,w,h,name):
    box(x+4,y+8,w,h,'#09141F',None,1,4)
    box(x,y,w,h,'#38393D','#101015',3,4)
    box(x+2,y+2,w-4,43,'#655443',None,1,3)
    box(x+4,y+4,w-8,35,'#907454')
    box(x+4,y+3,w-8,3,'#D5B379')
    for dx in (x+17,x+w-17):
        dot(dx,y+21,4.7,'#4E4338');ln(dx-2.3,y+20,dx+2,y+20,'#E9C995',1.6)
    txt(x+w/2+1,y+31,name,23,'bold','#413021','c')
    txt(x+w/2,y+29.5,name,23,'bold','#FFF2CA','c')
def mode(v):
    uibase();panel(91,87,466,177,'车门模式')
    box(112,154,422,79,'#26262A','#48484C',1,3)
    txt(136,204,'模式',22,'bold','#FFD586')
    box(201,165,312,55,'#171A1F','#625F58',1.3,3)
    txt(352,203,v,29,'bold','#A9EBDA','c')
    cursor(437,203)
def rows(tag):
    uibase()
    if tag=='wrong':
        items=[('到达前','500 米','开门','左侧','第 5 节')]
    elif tag in ('sound','tune','track'):
        items=[('发车后','5 秒','播放唱片','区间音乐',''),('到达前','300 米','播放唱片','报站录音','')]
    else:
        items=[('停车后','0 秒','开门','左侧','第 2–4 节'),('停车后','18 秒','关门','左侧','第 2–4 节')]
    if tag=='wrong':
        c.saveState()
        c.translate(0,-56)
        panel(63,32,522,180,'并行执行')
    else:panel(63,32,522,293,'并行执行')
    for i,(when,val,what,which,where) in enumerate(items):
        y=87+112*i
        bg='#282A2D'
        box(79,y,490,48,bg,None,1,2)
        txt(104,y+32,when,23,'bold','#FFD586')
        txt(526,y+32,val,24,'bold','#9FE6D8','r')
        txt(548,y+32,'+',21,'num','#D5CAB4','c')
        ln(101,y+49,101,y+78,'#8C9393',1.8);ln(101,y+78,118,y+78,'#8C9393',1.8)
        if what=='播放唱片':
            disk(144,y+78,19,'#FDCC6C' if i==0 else '#EA6476')
        else:
            box(134,y+61,20,34,'#B9BEC1','#232325',1.5)
            box(138,y+65,12,11,'#515A64')
            if what=='开门':box(144,y+61,9,34,'#272C32')
        txt(176,y+86,what,22,'bold','#FFF6E4')
        txt(339,y+86,which,21,'reg','#E0E0DD','c')
        txt(536,y+86,where,22,'bold','#F4E3BD','r')
    if tag=='again':cursor(445,222)
    elif tag=='wrong':
        cursor(413,114)
        c.restoreState()
    elif tag=='sound':cursor(413,270)
    else:cursor(410,165)
def slot():
    uibase();panel(103,67,442,218,'播放唱片')
    box(154,144,99,99,'#222327','#676762',2,3)
    disk(204,193,39,'#DA525B')
    txt(291,187,'报站录音',26,'bold','#F3E1B5')
    cursor(232,216);disk(268,244,27,'#DA525B')
def writeDisc():
    uibase();panel(60,34,528,290,'语音合成')
    box(82,100,484,107,'#232629','#64625B',1.2,3)
    txt(101,139,'由于本站站台较短，',21,'reg','#F2EEDF')
    txt(101,180,'请从二号至四号车厢左侧车门下车。',21,'reg','#F2EEDF')
    ln(420,159,420,184,'#FFF7CA',1.8)
    disk(134,261,33,'#B2B4AD')
    box(409,233,138,53,'#686762','#A39E8C',1,2)
    txt(478,268,'制作',23,'bold','#FFF7DD','c');cursor(517,263)
def frame(key,x=36,y=0,width=648):
    c.saveState();c.translate(x,-y);c.scale(width/FW,width/FW);clip(0,0,FW,FH)
    a,_,effect=key.partition('.')
    if a[:1] in files and a[1:].isdigit():
        k=3 if a[0] in 'ABG' else 2
        row,col0=divmod(int(a[1:])-1,k)
        q=1.027
        if effect=='edge':
            # 同一张手稿内，两节车的特写取景，留住近侧站台的边缘。
            q=1.98
            c.drawImage(files[a[0]],-FW*.961,-FH*k*q+FH*.690,k*FW*q,k*FH*q)
        else:
            c.drawImage(files[a[0]],-FW*col0*q-(q-1)*FW/2,FH*row*q+(q-1)*FH/2-k*FH*q,k*FW*q,k*FH*q)
        if effect in ('cars','stop'):
            for i,X in enumerate([82,207,327,447,565]):
                fill='#FFE3A3' if effect=='stop' and i in (1,2,3) else paper
                ln(X,121,X,168,'#534547',1.25)
                dot(X,110,17,fill,ink,1.45)
                txt(X,117,str(i+1),21,'num',ink,'c')
            if effect=='stop':
                box(141,300,370,43,paper,plum,1,3)
                for i,X in enumerate([207,327,447]):
                    txt(X,335,'一二三'[i],21,'bold',plum,'c')
                    ln(X-34,308,X+34,308,rose,2.3)
                ln(512,263,512,324,rose,2.3)
        if effect=='num':txt(446,34,'5',22,'num',ink,'c',4)
        if effect=='plate':txt(376,159,'请往前走',22,'bold','#553924','c',2)
        if effect=='pov':
            for s,l in [(ink,3),(paper,1.2)]:
                ln(316,182,332,182,s,l);ln(324,174,324,190,s,l)
        if effect=='sign':
            txt(324,163,'请往前走',33,'bold','#574336','c')
        if effect=='hello':
            box(15,14,184,42,paper,ink,1,3)
            txt(106,43,'新島鉃道   1.6',23,'bold',plum,'c')
    elif a=='mode':mode(effect)
    elif a=='rows':rows(effect)
    elif a=='slot':slot()
    elif a=='write':writeDisc()
    else:raise ValueError(key)
    c.restoreState()
    box(x,y,width,width*9/16,None,'#72665C',.9)
def heading(no,total,title,caption='新島鉃道  1.6    /    怎么下车'):
    box(36,26,6,20,rose)
    txt(52,44,caption,18,'bold',taupe)
    txt(684,45,'%02d / %02d'%(no,total),20,'num',rose,'r')
    txt(35,89,title,32,'bold',ink)
    assert fontw(title,'bold',32)<640
def label(x,y,kind):
    name,fg,bg=types[kind];w=103
    box(x,y,w,30,bg,None,1,3);txt(x+w/2,y+22,name,18,'bold',fg,'c')
def still():
    name=OUT/'三种画面.pdf'
    begin(name,W,1716);start(W,1716);heading(1,1,'五节车，三节站台')
    for i,(k,ty,s,remark) in enumerate([('D3.stop','S','你看这个站台。一、二、三……没了。','车先画满五节。黄线跟着数，数到四号门就断。'),('rows.right','U','二、三、四。这仨能下。','黄线接到时刻表。光标只扫一遍开门范围。'),('E1','R','「可以看到，非常的好用。」','按第一格的角度切回实车。等中间三扇打开再说。')]):
        y=120+i*526
        label(36,y,ty);ln(155,y+16,684,y+16,hair,1.3)
        frame(k,36,y+44)
        txt(36,y+449,s if s.startswith('「') else '「'+s+'」',24,'bold',plum)
        txt(36,y+486,remark,20,'reg',taupe)
    c.showPage();c.save()
    with fitz.open(name) as doc:
        doc[0].get_pixmap(matrix=fitz.Matrix(1.8,1.8),alpha=False).save(OUT/'三种画面.jpg',jpg_quality=93)
        doc[0].get_pixmap(matrix=fitz.Matrix(.79,.79),alpha=False).save(P/'look.jpg',jpg_quality=90)
def incident():
    name=OUT/'第四档.pdf'
    begin(name,W,1716);start(W,1716);heading(1,1,'那么，股尾前科模式是做什么用的呢？')
    panels=[
        ('mode.股尾前科','U','「站控、列控、列控超控，和股尾前科。」','四个名字一个语气。模式栏跟着滚轮逐个换。'),
        ('rows.wrong','U','「比如我们设置到站前五百米，开门。」','问句下掠过设置。最后两个字才给结果。'),
        ('D2','R','只听轮轨和滑门。','门外那根杆照常往后跑。门开到底，再等一根。')]
    for i,(key,kind,line,detail) in enumerate(panels):
        y=120+i*526
        label(36,y,kind);ln(155,y+16,684,y+16,hair,1.3)
        frame(key,36,y+44)
        txt(36,y+449,line,24,'bold',plum)
        txt(36,y+486,detail,20,'reg',taupe)
    c.showPage();c.save()
    with fitz.open(name) as doc:
        doc[0].get_pixmap(matrix=fitz.Matrix(1.8,1.8),alpha=False).save(OUT/'第四档.jpg',jpg_quality=93)
        doc[0].get_pixmap(matrix=fitz.Matrix(.79,.79),alpha=False).save(P/'look2.jpg',jpg_quality=90)
if __name__=='__main__':
    still()
    incident()
