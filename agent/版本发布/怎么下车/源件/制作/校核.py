from 出分镜 import *
import csv
import sys
ref=['开场','04A','04B','05','06','07','08A','08B','09']+['10'+x for x in 'ABCDEFGHI']+['11A','11B','12A','12B','13','14A','14B','15A','15B','16','17','18A','18B','19','20','21A','21B','22','23','24A','24B']
with (OUT/'分镜与台词.csv').open('r',encoding='utf-8-sig',newline='') as f:
    rows=list(csv.reader(f))[1:]
assert len(rows)==39 and [r[0] for r in rows]==ref
assert all(r[1]==d.chapter and r[2]==types[d.kind][0] and r[7]==d.line.replace('／／','\n') for r,d in zip(rows,shots))
assert all(x.end==y.start for x,y in zip(shots,shots[1:]))
doc=(OUT/'录音本.md').read_text(encoding='utf-8-sig')
sm={d.n:d for d in shots}
txtbody=''.join(d.line for d in shots).replace('／／','')
assert '站控，列控，列控超控，和股尾前科。那么股尾前科模式是做什么用的呢？比如我们设置到站前五百米，开门。' in txtbody
assert txtbody.count('可以看到，非常的好用。')==2 and txtbody.count('OK。')==1
assert sm['10H'].line=='—' and sm['10I'].line=='咱们选列控啊。'
assert (sm['22'].start-sm['19'].start)==170 and sm['22'].dt==20
assert '南湾站' in (OUT/'取景与剪辑.md').read_text(encoding='utf8') and '南湾站' not in sm['18A'].line
assert all('南湾站' in sm[k].title for k in ['15A','15B','16'])
assert all('短站' in sm[k].title for k in ['18A','18B','24A','24B'])
assert [d.n for d in shots if d.kind=='M']==['开场','11A','11B','12A','13','20','24A']
for f in ('分镜台本.md','取景与剪辑.md','录音本.md','分镜与台词.csv'):
    content=(OUT/f).read_text(encoding='utf-8-sig')
    assert not re.search(r'[CD]:\\|发车后 3 秒|发车后 5 秒关门|第三镜|电线杆下车|\ufffd|<<<<<<|>>>>>>',content)
    if f in ('分镜台本.md','录音本.md'):
        for d in shots:
            if d.line=='—':continue
            assert all(fragment in content for fragment in d.line.split('／／'))
        for target in re.findall(r'\]\(([^)\n]+)\)',content):
            assert (OUT/target).exists(),target
sheets=sorted(folder.glob('P*.jpg'))
assert len(sheets)==14
for f in sheets:
    im=fitz.Pixmap(str(f))
    assert im.width==1260 and im.height==3402 and f.stat().st_size<4_000_000
print('OK 14 mobile pages, 39 unique cues, matching 4 documents, exact example line, Nanwan, timings, local links')
