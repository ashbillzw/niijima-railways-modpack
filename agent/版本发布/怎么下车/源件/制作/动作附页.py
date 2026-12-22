"""第 14 页。角色姿势是拍摄意图，不代表模型已具备这些动作。"""
from 画面 import *
import 画面 as a
def poses():
    start()
    a.c.bookmarkPage('14')
    a.c.addOutlineEntry('毛球的动作 · 姿势参考','14')
    heading(14,14,'毛球的动作　·　姿势参考','新島鉃道  1.6    /    怎么下车   ·   游戏内动画')
    box(36,115,648,102,'#E3EFE8',None,1,5)
    txt(52,153,'In-game animation   /   拟用毛球的 YSM',22,'bold','#174F46')
    txt(52,192,'红衣小人沿用草图造型。实际模型、可用动作和驱动方式待核。',19,'reg',ink)
    parts=[('11A–11B','牌子刚好挡住视线',['G1','G2','G3.plate'],['先看窗','肘先抬','腕子转正'],
            '视线先到门窗。手从腰间沿小弧线往上，握点钉在木柄上。最后才把牌面转给镜头，停到四个字读完。',
            '别让木牌穿过玻璃。做不到连续举牌，就在手抬到胸口时切牌面近景。'),
           ('13','把一张唱片拿给人看',['G4','G5','G6'],['指尖碰边','盘缘离桌','红心朝外'],
            '先看手，再看盘。指尖碰到外缘才让唱片跟手走。手抬起来，盘面从椭圆转成圆，接下一镜的唱片槽。',
            '保住唱片的圆形和厚度。接触点不稳，就从成品槽切到举好唱片的手。'),
           ('19–20','慢半拍才看见五号',['G7','G8','G9.num'],['等门','探半步','只抬下巴'],
            '脚往前一点，重心过去，门没动。先停一拍，视线和下巴再往上抬。这才让门楣上的数字进画。',
            '门和车厢保持真实状态。抬头姿势不好控制，就切第一人称从门缝看到车号。')]
    for j,(sid,title,frames,steps,motion,cut) in enumerate(parts):
        y=253+449*j
        txt(36,y+24,sid,22,'num',rose)
        txt(172,y+24,title,25,'bold',plum)
        for k,(f,s) in enumerate(zip(frames,steps)):
            x=36+219*k
            frame(f,x,y+48,210)
            txt(x+105,y+200,s,20,'bold','#175B51','c')
        for k,s in enumerate((motion,cut)):
            lines,z=fit(s,'reg',20.8 if k==0 else 19.4,642,3,19)
            for i,t in enumerate(lines):txt(37,y+244+k*90+i*27,t,z,'reg',ink if k==0 else taupe)
        ln(36,y+412,684,y+412,hair,1.3)
    txt(36,1633,'挥手留两次',25,'bold',plum)
    frame('A1',36,1660,265)
    frame('F2',36,1822,178)
    for k,(s,top,x) in enumerate([('开场，手到肩旁，招一下就落下。说完直接切手绘的五节车。',1694,326),
        ('片尾，手掌停在车窗里面，手腕轻摆两下。让车带人出画，镜头不跟。',1851,236)]):
        lines,z=fit(s,'reg',21,681-x,4,19)
        for i,t in enumerate(lines):txt(x,top+30*i,t,z,'reg',ink)
    a.c.showPage()
