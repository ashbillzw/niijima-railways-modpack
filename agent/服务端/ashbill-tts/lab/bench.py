"""Use the worker's Python. Benchmark uncached text to full PCM WAV."""
import json,sys,time,subprocess,statistics as stats,struct,os,ctypes as ct
from pathlib import Path
root=Path(__file__).resolve().parents[1]
cfg=root/'config.local.json'
config=json.loads(cfg.read_text('utf-8-sig'))
(root/'var').mkdir(exist_ok=True)
if sys.platform=='win32':
    if config.get('gpuDeps'):
        sys.path.insert(0,config['gpuDeps'])
    import psutil
from time import perf_counter as now

short='まもなく、次の交差点を左折してください。'
mid=short+'この先、片側の車線が工事のため通行止めになっています。右側の車線をそのままお進みください。'
long=mid+'橋を渡ると、左手に大きな公園が見えます。次の信号を右に曲がり、駅の方向に進んでください。この先、しばらくは道なりに直進してください。交差点では歩行者や自転車に十分注意してください。目的地は道路の右側にあります。今日も一日、安全運転でお願いします。'
station='まもなく、新島駅に到着します。お出口は左側です。'
class Value(ct.Structure):
    _fields_=[('status',ct.c_ulong),('value',ct.c_double)]
class Item(ct.Structure):
    _fields_=[('name',ct.c_wchar_p),('val',Value)]
def gpu(pid):
    pdh=ct.windll.pdh
    q,c=ct.c_void_p(),ct.c_void_p()
    buf=ct.create_string_buffer(1024*1024)
    size,count=ct.c_ulong(len(buf)),ct.c_ulong()
    assert not pdh.PdhOpenQueryW(None,0,ct.byref(q))
    try:
        assert not pdh.PdhAddEnglishCounterW(q,r'\GPU Process Memory(*)\Dedicated Usage',0,ct.byref(c))
        assert not pdh.PdhCollectQueryData(q)
        assert not pdh.PdhGetFormattedCounterArrayW(c,512,ct.byref(size),ct.byref(count),buf)
        arr=ct.cast(buf,ct.POINTER(Item))
        return round(sum(arr[i].val.value for i in range(count.value) if arr[i].name.startswith(f'pid_{pid}_') and arr[i].val.status in (0,1))/1048576)
    finally:
        pdh.PdhCloseQuery(q)
def run(mode):
    def speak(text):
        t=now()
        p.stdin.write((json.dumps(text)+'\n').encode())
        p.stdin.flush()
        size=struct.unpack('<I',p.stdout.read(4))[0]
        data=p.stdout.read(size)
        assert len(data)==size and size>44 and data[:4]==b'RIFF' and data[8:12]==b'WAVE'
        assert struct.unpack_from('<I',data,24)[0]==32000 and struct.unpack_from('<I',data,40)[0]==size-44
        return [round(now()-t,4),round((size-44)/64000,3)],data
    f=open(root/f'var/{mode}.err','wb')
    start=now()
    env=dict(os.environ,OMP_NUM_THREADS=str(config['threads']))
    if mode=='cpu':
        env.update(CUDA_VISIBLE_DEVICES='-1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    p=subprocess.Popen([sys.executable,'-B','-X','utf8',str(root/'worker.py'),str(cfg),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=f,env=env)
    result={'engine':mode,'threads':config['threads']}
    try:
        assert p.stdout.read(4)==b'RDY1',mode
        result['load']=round(now()-start,4)
        speak(short)
        result['first']=round(now()-start,4)
        print(mode,result,flush=True)
        for key,t in [('short',short),('mid',mid),('long',long),('station',station)]:
            rows=[]
            for i in range(3):
                row,wav=speak(t)
                rows.append(row)
                if i==0 and key=='station':
                    (root/f'var/{mode}.wav').write_bytes(wav)
            result[key]=rows
            print(mode,key,rows,'median',stats.median(t for t,_ in rows),flush=True)
        time.sleep(1)
        if sys.platform=='win32':
            procs=[psutil.Process(p.pid)]+psutil.Process(p.pid).children(recursive=True)
            proc=max(procs,key=lambda x:x.memory_info().rss)
            result['rss']=round(proc.memory_info().rss/1048576)
            try:
                result['gpu']=gpu(proc.pid)
            except AssertionError:
                result['gpu']=None
        else:
            lines=Path(f'/proc/{p.pid}/status').read_text().splitlines()
            sizes={s.split(':')[0]:int(s.split()[1]) for s in lines if s.startswith(('VmRSS:', 'VmHWM:'))}
            result.update(rss=round(sizes['VmRSS']/1024),peak=round(sizes['VmHWM']/1024),gpu=None)
        (root/f'var/bench-{mode}.json').write_text(json.dumps(result,indent=2))
        print(mode,'rss MiB',result['rss'],'peak MiB',result.get('peak'),'gpu MiB',result['gpu'],flush=True)
    finally:
        p.stdin.close()
        try:p.wait(10)
        except subprocess.TimeoutExpired:p.kill()
        f.close()
for m in sys.argv[1:] or (['cpu'] if config['engine']=='cpu' else ['graph','native','hybrid','cpu']):
    run(m)
