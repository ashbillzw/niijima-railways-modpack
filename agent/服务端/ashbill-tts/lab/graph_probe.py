import time,sys,json
from pathlib import Path
t=time.perf_counter()
base=Path(__file__).resolve().parents[1]
cfg=json.loads((base/'config.local.json').read_text('utf-8-sig'))
sys.path[:0]=[str(base),cfg['voiceRoot']]
import speak as s
import torch
from graph import GraphDecoder
def log(*a): print(round(time.perf_counter()-t,3),*a,file=s.wire,flush=True)
s.setup()
with torch.no_grad():
    d=GraphDecoder(s)
    log('capture ok')
    for sentence in ['次は、新島です。','まもなく、次の交差点を左折してください。','この先、片側の車線が工事のため通行止めになっています。']:
        ids=s.phones(sentence)
        a,k,v=d.start(ids)
        g=s.gpt
        errors=[]
        for j in range(90):
            tok=a[:,:1024].argmax(1,keepdim=True)
            p=g.ar_audio_position
            x=g.ar_audio_embedding(tok)*p.x_scale+p.alpha*d.pe[:,s.prompt.size(1)+j]
            o,k,v=g.t2s_transformer.decode_next_token(x,k,v)
            a=g.ar_predict_layer(o[:,-1])
            b=d.advance(tok)
            errors.append((float((b-a).abs().max()),float(torch.cosine_similarity(a.float(),b.float())), int(a.argmax()==b.argmax())))
        log('max error, min cos, matches', max(x[0] for x in errors),min(x[1] for x in errors),sum(x[2] for x in errors))
        for i in range(2):
            start=time.perf_counter()
            data=d.render(ids,312)
            log(sentence,len(data)/32000,time.perf_counter()-start, data.max())
