"""按镜号静态翻看。无脚本、无外部网络请求。"""
import io,base64,collections
from html import escape as e
from html.parser import HTMLParser
from 出分镜 import *
def target(i):return '#s%02d'%(i%len(shots)+1)
def emit(p,i,scale,quality):
    d=shots[i]
    y=119+(i%3)*610+43
    r=fitz.Rect(36.55,y+.55,36+FW-.55,y+FH-.55)
    im=p.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=r,alpha=False)
    src=base64.b64encode(im.tobytes('jpg',jpg_quality=quality)).decode('ascii')
    nav=''.join(f'<a href="{target(k)}"'+(' aria-current="step"' if k==i else '')+'>'+x.n+'</a>' for k,x in enumerate(shots))
    line=e(spoken(d)).replace('／／','<br>')
    return f'''<section id="{target(i)[1:]}" class="{'first' if i==0 else 'shot'}">
<header>新島鉃道 1.6　/　怎么下车　·　分镜试稿<small>{i+1:02d} / {len(shots)}</small></header>
<h1>{e(d.chapter)}</h1>
<div class="heading"><div class="marks"><span class="id">{d.n}</span><span class="tag {d.kind}">{types[d.kind][0]}</span></div><span class="tt">{time(d.start)} — {time(d.end)}　{length(d.dt)}s</span></div>
<div class="grid"><figure><a style="display:block" href="{target(i+1)}" aria-label="下一格"><img src="data:image/jpeg;base64,{src}" alt="{e(d.motion)}"></a>
<blockquote>{line}</blockquote></figure>
<aside><h2>{e(d.title)}</h2><p>{e(d.motion)}</p><p class="audio">{e(d.sound)}</p></aside></div>
<nav><a href="{target(i-1)}">‹　上一格</a><progress value="{i+1}" max="{len(shots)}"></progress><a href="{target(i+1)}">{'下一格　›' if i<38 else '回开场　↺'}</a></nav>
<footer>{nav}</footer></section>'''
def html(scale,quality):
    css=(P/'翻页.css').read_text(encoding='utf8')
    with fitz.open(pdf) as doc:
        pages=[emit(doc[i//3],i,scale,quality) for i in range(len(shots))]
    result='''<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>怎么下车 · 新島鉃道 1.6 分镜</title><style>'''+css+'</style><body><main>'+''.join(pages[1:]+pages[:1])+'</main></body></html>'
    return result
class Check(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=set();self.dest=[];self.images=0;self.sequence=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        assert not tag in ('iframe','object','script','embed','form','link')
        if tag=='section':
            assert d['id'] not in self.ids
            self.ids.add(d['id']);self.sequence.append(d['id'])
        if tag=='a':
            assert d.get('href','').startswith('#')
            self.dest.append(d['href'][1:])
        if tag=='img':
            assert d['src'].startswith('data:image/jpeg;base64,')
            pix=fitz.Pixmap(base64.b64decode(d['src'].split(',',1)[1],validate=True))
            assert pix.width>700 and abs(pix.width/pix.height-16/9)<.015
            self.images+=1
if __name__=='__main__':
    h=html(1.64,89)
    if len(h.encode('utf8'))>8700000:h=html(1.44,85)
    x=Check();x.feed(h);x.close()
    assert len(x.ids)==x.images==len(shots)==39 and not set(x.dest)-x.ids
    assert x.sequence[-1]=='s01' and len(x.dest)==39*42
    for j,key in enumerate(x.sequence):
        i=int(key[1:])-1
        assert x.dest[j*42:j*42+3]==[target(k)[1:] for k in (i+1,i-1,i+1)]
    out=OUT/'1.6-怎么下车-逐格翻看.html'
    out.write_text(h,encoding='utf8')
    print('offline file',out.stat().st_size,'bytes',x.images,'frames',len(x.dest),'internal links; no scripts or external assets')
