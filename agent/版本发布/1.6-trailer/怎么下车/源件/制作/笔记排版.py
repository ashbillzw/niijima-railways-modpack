from 画面 import *
from 读片手记 import data,notes,sec
import 画面 as a
import runpy
runpy.run_path(str(P/'读片手记.py'),run_name='__main__')
title='1.5《电力列车》　/　复看手记'
release=OUT/'1.5-电力列车-复看手记.pdf'
mobile=OUT/'手机笔记'
mobile.mkdir(exist_ok=True)
N=9
h=1632
vad='0.48-0.86 1.41-4.19 4.55-7.36 7.91-11.45 13.09-17.89 19.01-23.45 23.87-24.54 31.62-35.49 36.07-43.42 43.81-45.73 54.15-56.38 56.74-57.79 65.35-65.76 66.34-73.21 78.40-82.14 82.53-83.90 84.32-86.05 86.63-87.29 87.65-92.32 92.74-95.10 109.06-109.37 119.39-120.89 126.79-129.92 135.39-137.73 138.15-139.97 149.70-151.61 154.37-161.05 164.51-165.76 166.24-169.53 169.92-176.54 176.93-179.74 182.24-183.45 189.83-190.27 190.72-191.52 199.46-202.14 204.16-204.57 205.31-207.97 208.35-210.05 210.53-218.01 218.40-218.88'
marks=[tuple(map(float,pair.split('-'))) for pair in vad.split(' ')]
assert abs(sum(j-i for i,j in marks)-107.2)<.1
def paragraph(x,y,t,w,n,z=21,step=30,color=ink,font='reg',minz=18.5):
    ls,fsize=fit(t,font,z,w,n,minz)
    for i,s in enumerate(ls):
        txt(x,y+step*i,s,fsize,font,color)
    return y+(len(ls)-1)*step
def page(i,s):
    start(W,h);heading(i,N,s,title)
    a.c.bookmarkPage('note'+str(i));a.c.addOutlineEntry(s,'note'+str(i))
def bar(t0,t1,x,y,length,height):
    box(x,y,length,height,'#E7DECF',None,1,1)
    for s,b in marks:
        if s>=t1 or b<=t0:continue
        start1=(max(s,t0)-t0)*length/(t1-t0)
        end1=(min(b,t1)-t0)*length/(t1-t0)
        box(x+start1,y,end1-start1,height,'#AD4662')
def footer(msg):
    ln(36,h-69,684,h-69,hair,1)
    paragraph(36,h-36,msg,648,1,16,23,taupe,'reg',14.5)
def leafHeader(i):
    texts=['站在车顶就开始讲','车没走远，镜头就等着','第一遍，真的好用','带着问题走回来','再看一眼用掉多少','换台机器接着试','第二遍，还是好用','还在原地，说完再走']
    page(i+2,texts[i])
    bar(0,220,36,121,648,9)
    g0=sec(data[i*4][0]);g1=sec(data[min(30,i*4+3)][1])
    x0=36+g0*648/220;x1=36+g1*648/220
    ln(x0,138,x1,138,ink,2.2)
    txt(36,166,'00:00',16,'num',taupe)
    txt(684,166,'03:40',16,'num',taupe,'r')
    txt(360,166,'玫红为估计有人声的时段，黑线为本页',16,'reg',taupe,'c')
def item(d,y):
    t0,t1,s,p,l=d
    box(36,y,153,34,ink,None,1,3)
    txt(112.5,y+24,t0+'–'+t1,19,'num',paper,'c')
    a.c.linkURL('https://www.bilibili.com/video/BV1SR1GBAEh9/?t='+str(sec(t0)),(36,h-y-34,189,h-y),relative=0,thickness=0)
    txt(205,y+26,s,25,'bold',plum)
    bar(sec(t0),sec(t1),36,y+53,648,6)
    cy=paragraph(37,y+98,p,643,4,21.5,30)
    ly=cy+26
    ls,z=fit(l,'reg',20,543,3,18)
    box(36,ly,648,len(ls)*27+21,'#F5EDE1',None,1,5)
    txt(51,ly+31,'1.6',20,'num',rose)
    for i,v in enumerate(ls):txt(113,ly+31+i*27,v,z,'reg',plum)
    assert ly+len(ls)*27+21<=y+321,(s,ly+len(ls)*27+21-y)
begin(release,W,h,'AshBill《电力列车》复看手记')
page(1,'他开完飞机，还真去查了油箱')
box(36,117,648,132,'#F6ECDD',None,1,5)
paragraph(54,153,'「表面上在教玩家怎么玩，实际上要拍到让人想立刻进服。」',603,2,22,30,plum,'bold')
txt(55,224,'《新岛通讯》创刊号策划　·　配套视频',17,'reg',taupe)
for j,(t,l) in enumerate(notes):
    y=283+179*j
    txt(36,y+23,'%02d'%(j+1),21,'num',rose)
    txt(89,y+24,t,23,'bold',ink)
    ln(36,y+42,684,y+42,hair,.96)
    yy=paragraph(37,y+76,l,642,4,20.8,28,taupe)
    assert yy<y+170
footer('1.5 的节奏怎么借给《怎么下车》　·　后八页按原片时间逐段回看')
a.c.showPage()
for i in range(8):
    leafHeader(i)
    for j,d in enumerate(data[i*4:i*4+4]):item(d,201+j*337)
    if i==7:
        y=1210
        box(36,y,648,301,'#F5EDE1',None,1,6)
        txt(58,y+43,'读数、短答和停顿',24,'bold',plum)
        paragraph(58,y+84,'直升机起飞前后，槽位从 1000 mB 变为 965 mB。上一次开完小车也回去看过油。第二次荒唐，恰好因为他做得一样认真。',596,3,20,28)
        paragraph(58,y+193,'全片 220 秒，逐秒查画面和字幕。全长音轨检测到约 107 秒有人声。检测可能漏句，浅色区域仍有游戏声。没有连续听音，不推定录音方式。',596,4,19.5,26,taupe)
    footer('点击时间码跳回原片　·　上方为原片内容，下方为《怎么下车》的拍法')
    a.c.showPage()
a.c.save()
with fitz.open(release) as doc:
    assert len(doc)==len(doc.get_toc())==9
    assert sum(len(p.get_links()) for p in doc)==31
    for i,p in enumerate(doc):
        assert '\ufffd' not in p.get_text()
        for b in p.get_text('blocks'):
            if b[6]==0:assert b[0]>=12 and b[1]>8 and b[2]<W-12 and b[3]<h-6,b
        p.get_pixmap(matrix=fitz.Matrix(1.7,1.7),alpha=False).save(mobile/('N%02d.jpg'%(i+1)),jpg_quality=91)
        if i in (0,2,8):p.get_pixmap(matrix=fitz.Matrix(.73,.73),alpha=False).save(P/('N%02d.jpg'%(i+1)),jpg_quality=85)
print('9 pages, 31 time links, 7 principles, size',release.stat().st_size)
