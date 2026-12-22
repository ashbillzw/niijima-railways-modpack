"""合并跨镜的口播，保留停顿和必要的动作提示。"""
from 出分镜 import OUT, shots

def write(name,t):
    (OUT/name).write_text(t,encoding='utf-8-sig')
byid={d.n:d for d in shots}
def joinids(ids):
    return ''.join(byid[i].line for i in ids.split(' ')).replace('／／','\n')
sequence=[
('开场 04A 04B',''),
('05','笔尖伸出去，下面是海。'),
('06 07',''),
('08A 08B',''),
('09','看着中间三节全开完。'),
('10A','留一条干声。'),
('10B 10C 10D 10E','一口气，别在第四项拐弯。'),
('10F 10G','说到开门，切车里。'),
('10H','让两根杆从门口过去。'),
('10I',''),
('11A',''),
('11B 12A',''),
('12B 13',''),
('14A 14B',''),
('15A','等牵引声先走两秒。'),
('15B','听完一小段，等车尾出画。'),
('16','空站台留两拍。'),
('17','歌跟着回到车里。'),
('18A','单录广播。'),
('18B 19','演示一下说完，切进五号。'),
('20','直接用 10A。'),
('21A',''),
('21B','脚步。'),
('22','关严那一帧。'),
('23','核对读数。'),
('24A','好好把祝福说完。'),
('24B','人出画。')]
assert [s for ids,_ in sequence for s in ids.split()]==[s.n for s in shots]
lines=[]
for ids,s in sequence:
    i=ids.split()
    cue=i[0] if len(i)==1 else i[0]+'–'+i[-1]
    text=joinids(ids)
    lines.append('【'+cue+'】'+('（'+s+'）' if s else '')+('\n'+text if text!='—' else ''))
write('连读台词.txt','新島鉃道 1.6　怎么下车\n\n'+'\n\n'.join(lines)+'\n')
