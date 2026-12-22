from 画面 import *
import 画面 as a
import csv, collections
from types import SimpleNamespace
def time(t):
    return '%02d:%02d.%d'%(t//600,t//10%60,t%10)
def length(t):
    return '%g'%(t/10)
def spoken(d):
    if d.line=='—':return '〔无口播〕'
    return ('广播　' if d.n=='18A' else '')+'「'+d.line.replace('／／','」／／「')+'」'
def pathdata():
    chapter=''
    shots=[]
    t=0
    for l in (P/'分镜.tsv').read_text(encoding='utf8').splitlines():
        if not l.strip():continue
        if l.startswith('# '):chapter=l[2:];continue
        n,kind,key,du,title,line,motion,sound=l.split('\t');dt=round(float(du)*10)
        shots.append(SimpleNamespace(n=n,kind=kind,key=key,dt=dt,title=title,line=line,motion=motion,sound=sound,start=t,end=t+dt,chapter=chapter))
        t+=dt
    assert len(set(d.n for d in shots))==len(shots)==39
    assert len(set(d.chapter for d in shots))==13
    return shots
shots=pathdata()
folder=OUT/'手机分镜'
folder.mkdir(exist_ok=True)
pdf=OUT/'1.6-怎么下车-完整分镜与台词.pdf'
def drawshot(d,y):
    x=36
    box(x,y,65,30,ink,None,1,3)
    txt(x+32.5,y+22,d.n,17 if d.n=='开场' else 20,'bold' if d.n=='开场' else 'num',paper,'c')
    label(110,y,d.kind)
    txt(228,y+22,d.title,19,'bold',taupe)
    xt=228+fontw(d.title,'bold',19)
    assert xt<529,d.title
    txt(684,y+22,time(d.start)+'   '+length(d.dt)+'s',17,'num',rose,'r')
    if xt<506:ln(xt+15,y+15,520,y+15,hair,1)
    frame(d.key,x,y+43)
    if d.line!='—':
        words=spoken(d)
        if d.n=='18A':words=words.replace('较短，','较短，／／')
        ls,s=fit(words,'bold',24.5,647,2,20)
        for i,line in enumerate(ls):txt(x,y+449+i*33,line,s,'bold',plum)
    else:
        ln(x+1,y+441,x+28,y+441,rose,2)
        txt(x+40,y+449,'无口播',21,'bold',taupe)
        ls=['']
    top=y+(495 if len(ls)==1 else 517)
    ms,sz=fit(d.motion,'reg',20.5,646,2,18.5)
    for i,line in enumerate(ms):txt(x+1,top+i*28,line,sz,'reg',ink)
    sy=top+(len(ms)-1)*28+35
    ss,z=fit(d.sound,'reg',18.8,616,1,16.5)
    for dx,ht in enumerate([3,6,10,6,3]):
        xx=x+2+dx*4
        ln(xx,sy-7-ht,xx,sy-7+ht,types[d.kind][1],2)
    txt(66,sy,ss[0],z,'reg',taupe)
    assert sy<=y+582
    if sy>1929:raise ValueError(d)
def proof():
    from 动作附页 import poses
    begin(pdf)
    for page in range(13):
        subset=shots[3*page:3*page+3]
        assert len(set(d.chapter for d in subset))==1
        start()
        a.c.bookmarkPage(str(page+1));a.c.addOutlineEntry(subset[0].chapter,str(page+1))
        heading(page+1,14,subset[0].chapter,'新島鉃道  1.6    /    怎么下车   ·   分镜试稿')
        for i,d in enumerate(subset):
            if i:ln(36,103+i*610,684,103+i*610,hair,.9)
            drawshot(d,119+i*610)
        a.c.showPage()
    poses()
    a.c.save()
def export():
    with fitz.open(pdf) as doc:
        assert len(doc)==len(doc.get_toc())==14
        for i,p in enumerate(doc):
            body=p.get_text()
            assert '\ufffd' not in body
            assert (shots[i*3].chapter if i<13 else '姿势参考') in body
            for d in shots[3*i:3*i+3]:
                assert d.n in body and d.title in body and types[d.kind][0] in body
                if d.line!='—':
                    for piece in d.line.split('／／'):
                        assert ''.join(piece.split()) in ''.join(body.split()),piece
            for b in p.get_text('blocks'):
                if b[6]==0:assert b[0]>5 and b[1]>=5 and b[2]<W-5 and b[3]<H-5,b
            p.get_pixmap(matrix=fitz.Matrix(1.75,1.75),alpha=False).save(folder/('P%02d.jpg'%(i+1)),jpg_quality=92)
            p.get_pixmap(matrix=fitz.Matrix(.68,.68),alpha=False).save(P/('校样%02d.jpg'%(i+1)),jpg_quality=88)
def scripts():
    introm='''# 新島鉃道 1.6 · 怎么下车

[分镜 PDF](1.6-怎么下车-完整分镜与台词.pdf)　[口播本](录音本.md)　[取景与剪辑](取景与剪辑.md)　[1.5 复看笔记](1.5-电力列车-复看笔记.md)

**表面上在教玩家怎么玩，实际上要拍到让人想立刻进服。** 这次主包教人下车。全车最需要这套报站系统的，是写这套系统的人。

原镜号保留，从简短开场直接接 04。字母是同一镜的动作拆分。时间按试读估排，全片不锁时。实拍指正常游戏动作。纯 UI 只见独立界面。手绘动图用连续草图标运动。游戏内动画（in-game animation）拟驱动毛球的 YSM 和道具，动作见[第 14 页](手机分镜/P14.jpg)。本稿均为静态示意。

南湾站拍进出站。短站另选，后续可考虑在录像专用备份里另搭。五百米等数值用于本版台词和画面对应，正式拍摄按效果调整。'''
    md=[introm]
    voice=['# 《怎么下车》录音本','每行开头是原镜号。空行给动作。四档连读，500 米之后两个字压着开门说。10A 和 20 共用同一条干声。18A 另留作车载广播。']
    for i,d in enumerate(shots):
        if i%3==0:
            md.append('## %02d　%s　[图](手机分镜/P%02d.jpg)'%(i//3+1,d.chapter,i//3+1))
            voice.append('## '+d.chapter)
        cue=spoken(d).replace('／／','  \n')
        md.append(f'### {d.n}　{types[d.kind][0]}　{d.title}　{time(d.start)}–{time(d.end)}\n\n**{cue}**\n\n{d.motion}　{d.sound}')
        vo=d.line.replace('／／','  \n')
        if vo=='—':vo='*（'+d.sound+'）*'
        voice.append('**'+d.n+('　广播' if d.n=='18A' else '　沿用 10A' if d.n=='20' else '')+'**　'+vo)
    for name,body in [('分镜台本',md),('录音本',voice)]:
        (OUT/(name+'.md')).write_text('\n\n'.join(body)+'\n',encoding='utf-8-sig')
    with (OUT/'分镜与台词.csv').open('w',encoding='utf-8-sig',newline='') as f:
        c=csv.writer(f)
        c.writerow(['镜号','段落','画面类型','试读起点','试读终点','估秒','机位与节拍','口播或广播','画面与动作','声音与剪辑','手机页'])
        for i,d in enumerate(shots):
            c.writerow([d.n,d.chapter,types[d.kind][0],time(d.start),time(d.end),length(d.dt),d.title,d.line.replace('／／','\n'),d.motion,d.sound,'P%02d'%(i//3+1)])
if __name__=='__main__':
    proof();export();scripts()
    print(len(shots),time(shots[-1].end),collections.Counter(types[d.kind][0] for d in shots),pdf.stat().st_size)
    print([(d.n,time(d.start),length(d.dt)) for d in shots[29:]])
    print([(d.n,len(re.sub(r'[^0-9一-龥]','',d.line)),d.dt/10) for d in shots if len(re.sub(r'[^0-9一-龥]','',d.line))>d.dt*.61])
