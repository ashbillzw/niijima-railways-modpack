"""Side-by-side speech regression from the same phone frontend. Run outside the service."""
from pathlib import Path
import os,sys,json,time
base=Path(__file__).resolve().parents[1]
cfg=json.loads((base/'config.local.json').read_text('utf-8-sig'))
sys.path.insert(0,str(base))
from synthesis import Engine,segments
engine=Engine(cfg,'graph')
s=engine.backend.s
import torch
import numpy as np
phrases=[
 '次は、新島です。',
 'まもなく、新島駅に到着します。お出口は左側です。',
 '本日も、ご乗車いただき、ありがとうございます。',
 '午前8時25分発、快速、東京行きは、3番線から発車します。',
 '今日の天気は晴れ、午後からは、にわか雨が降るかもしれません。',
 '足元にご注意ください。',
 'この電車は、各駅に停車します。',
 'ただいま、信号待ちのため、しばらく停車いたします。',
 'こんにちは！今日はどこに行きましょうか？',
 '新宿、渋谷、品川の順に停まります。',
 'こちらは、音声合成のテストです。',
 '明日は、朝から図書館で勉強する予定です。']
def render(name):
    out=[]
    for i,t in enumerate(phrases):
        a=time.perf_counter()
        wav=engine.synthesize(t)
        dt=time.perf_counter()-a
        (base/f'var/{name}-{i}.wav').write_bytes(wav)
        pcm=np.frombuffer(wav[44:],dtype='<i2').astype(float)/32768
        out.append([round(dt,4),round(len(pcm)/32000,3),round(float(np.mean(pcm**2)**.5),4)])
        print(name,i,out[-1],flush=True,file=s.wire)
    return out
result={'phrases':phrases,'graph':render('graph')}
engine.backend.decoder=None
result['native']=render('native')
(base/'var/listen.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
