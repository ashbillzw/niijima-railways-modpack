import time,sys,os,json
from pathlib import Path
start=time.perf_counter()
base=Path(__file__).resolve().parents[1]
cfg=json.loads((base/'config.local.json').read_text('utf-8-sig'))
sys.path.insert(0,cfg['voiceRoot'])
import speak as s
def log(*args): print(round(time.perf_counter()-start,3),*args,file=s.wire,flush=True)
log('import',s.DEV)
assert s.DEV=='cuda'
s.setup()
log('ready')
for text in ['まもなく、次の交差点を左折してください。','次は、新島です。','まもなく、次の交差点を左折してください。','この先、片側の車線が工事のため通行止めになっています。']:
    t=time.perf_counter()
    out=s.segment(text,312)
    log(text,len(out)/s.sample_rate, time.perf_counter()-t, s.torch.cuda.max_memory_allocated()/1048576)
