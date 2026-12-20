"""Run the CPU-only timing suite, sample existing local MC status files without RCON."""
import json, os, pathlib, statistics, subprocess, sys, time
root=pathlib.Path(__file__).resolve().parents[1]
out=root/'var'
out.mkdir(exist_ok=True)
data=[]
seen={}
names=('create-cn','train-cn')
def sample(stage):
    for name in names:
        try:
            s=json.loads(pathlib.Path('/var/www/minecraft-backup/v3/status',name+'.json').read_text())
            if not s['running'] or s['sampledAt']==seen.get(name) or abs(time.time()-s['sampledAt']/1000)>8:continue
            seen[name]=s['sampledAt']
            data.append([name,stage,s['sampledAt'],s['mspt'],s['onlinePlayers']])
        except (KeyError,OSError,ValueError):
            pass
def report(stage):
    for name in names:
        rows=[d for d in data if d[:2]==[name,stage]]
        if rows:
            v=sorted(d[3] for d in rows)
            print(name,stage,len(v),'median/max MSPT',round(statistics.median(v),2),round(max(v),2),'players',max(d[4] for d in rows),flush=True)
    (out/'mspt.json').write_text(json.dumps(data))
print('affinity',sorted(os.sched_getaffinity(0)),flush=True)
assert len(os.sched_getaffinity(0))<=2
for _ in range(15):
    sample('before')
    time.sleep(1)
report('before')
with subprocess.Popen([sys.executable,'-B','-u',str(root/'lab/bench.py'),'cpu']) as p:
    while p.poll() is None:
        sample('during')
        time.sleep(1)
    report('during')
    if p.returncode:
        sys.exit(p.returncode)
for _ in range(10):
    sample('after')
    time.sleep(1)
report('after')
