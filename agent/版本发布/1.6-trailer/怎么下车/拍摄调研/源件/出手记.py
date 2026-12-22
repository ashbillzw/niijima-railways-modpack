"""在新的输出目录排版。需要同份分镜的重排结果，原画和卡片都不覆盖。"""
from pathlib import Path
import argparse, sys, re
from 阅读入口 import links
from 拍摄页 import pages
import fitz
parser=argparse.ArgumentParser()
parser.add_argument("source", type=Path, help="分镜重排产物中有画面.py 的目录")
parser.add_argument("dest", type=Path)
args=parser.parse_args()
sys.path.insert(0,str(args.source.resolve()))
import 画面 as a
from 画面 import box,ln,txt,dot,frame,fontw,fit,splitline,rose,ink,hair,plum,taupe,paper
root=args.dest
root.mkdir(parents=True,exist_ok=False)
pdf=root/'怎么下车-拍摄手记.pdf'
teal='#185D53'
pale='#E4F0E9'
W,H=720,1180
a.begin(pdf,W,H,'新島鉃道 1.6 · 怎么下车 / 拍摄手记')
def oneline(x,y,t,size=23,f='bold',color=ink,align='l',maxw=648):
    assert fontw(t,f,size)<=maxw,(t,fontw(t,f,size))
    txt(x,y,t,size,f,color,align)
def para(x,y,t,sz,f,color,leading):
    lines=splitline(t,sz,f,648)
    for j,s in enumerate(lines):
        oneline(x,y+j*leading,s,sz,f,color)
    return len(lines)*leading
for i,(title,sid,art,caption,blocks,summary,sourcekeys) in enumerate(pages,1):
    a.start(W,H)
    c=a.c
    key='take'+str(i)
    c.bookmarkPage(key)
    c.addOutlineEntry(sid+'   '+title,key)
    box(36,26,6,19,rose)
    oneline(54,43,'新島鉃道   1.6    /    怎么下车     ·     拍摄手记',18,'bold',taupe)
    oneline(684,44,f'{i:02d} / {len(pages):02d}',20,'num',rose,'r')
    oneline(36,92,title,37,'bold',ink,maxw=510)
    chipw=117
    box(684-chipw,56,chipw,46,pale,None,1,5)
    oneline(684-chipw/2,88,('镜 ' if i!=2 else '')+sid,22,'bold',teal,'c',114)
    if isinstance(art,list):
        for j,k in enumerate(art):
            x=36+220*j
            frame(k,x,130,208)
            oneline(x+104,286,caption[j],23,'bold',plum,'c',206)
        ln(65,321,650,321,hair,2.5)
        for j in range(3):
            dot(140+220*j,321,7,rose,paper,2)
        box(36,355,648,97,'#FAEDD9',None,1,6)
        if i==3:
            oneline(54,395,'「诶，还真能。给它刻到一张唱片上。」',25,'bold',plum)
            oneline(54,430,'红心转到正面，下一镜切时刻表上的唱片槽。',21,'reg',taupe)
        else:
            oneline(54,395,'门上方的数字，是这一镜最晚出现的东西。',24,'bold',plum)
            oneline(54,430,'如果身体不好控制，用主观视角沿门缝向上看。',21,'reg',taupe)
        top=489
    else:
        frame(art,36,122,648)
        oneline(36,523,caption,21,'reg',taupe)
        top=559
    for fontsize in (24,23.5,23,22.5,22,21.5,21,20.5,20):
        leading=fontsize*1.435
        counts=[len(splitline(b,fontsize,'reg',648)) for _,b in blocks]
        blockH=sum(counts)*leading+len(blocks)*44
        gap=(1052-top-blockH)/2
        if gap>=14:break
    assert gap>=11, (title,counts,blockH)
    gap=min(gap,40)
    y=top
    for num,(sub,body) in enumerate(blocks):
        oneline(36,y+23,f'{num+1:02d}',23,'num',rose)
        oneline(83,y+23,sub,25,'bold',teal,maxw=598)
        y+=44
        y+=para(36,y+17,body,fontsize,'reg',ink,leading)
        if num!=2:y+=gap
    assert y<1054, (i,y)
    print('page',i,'nlines',counts,'pt',fontsize,'end',round(y))
    ln(36,1064,684,1064,hair,1.5)
    oneline(36,1100,summary,20,'bold',plum)
    oneline(36,1150,'出处',19,'bold',taupe)
    x=102
    for src in sourcekeys.split():
        t,link=links[src]
        width=fontw(t,'bold',19)
        assert x+width<=684,(i,t)
        oneline(x,1150,t,19,'bold',teal)
        ln(x,1157,x+width,1157,'#8EAEA3',1.2)
        c.linkURL(link,(x-6,-1165,x+width+6,-1122),relative=1,thickness=0)
        x+=width+29
    c.showPage()
a.c.save()
with fitz.open(pdf) as f:
    assert len(f)==len(pages)==len(f.get_toc())
    for i,p in enumerate(f,1):
        ann=p.get_links()
        assert [rec['uri'] for rec in ann]==[links[x][1] for x in pages[i-1][-1].split()]
        assert all(1120 <= rec['from'].y0 <= 1124 for rec in ann)
        assert pages[i-1][0] in p.get_text()
        for x0,y0,x1,y1,*_ in p.get_text('blocks'):
            assert 0<=x0<x1<=W and 2<=y0<y1<=H,(i,x0,y0,x1,y1)
        p.get_pixmap(alpha=False).save(root/f'拍摄手记-{i:02d}.jpg',jpg_quality=94)
    print('PDF ok',pdf.stat().st_size,'bytes')
