"""Reproduce one design without modifying the supplied editable masters.
Only Python's standard library is required for generation and validation.
"""
from pathlib import Path
from datetime import datetime
import argparse, hashlib, json, shutil, subprocess, sys
FOLDER=Path(__file__).resolve().parent
def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--into',type=Path,help='Destination directory, must not exist')
    args=ap.parse_args()
    cfg=json.loads((FOLDER/'design.json').read_text(encoding='utf-8'))
    v=cfg['variant']
    if v != 3: raise ValueError('Expected SS001 variant 03')
    tag=f'shizuka_ss001_{v:02d}'
    out=(args.into or FOLDER/('rebuild-'+datetime.now().strftime('%Y%m%d-%H%M%S'))).resolve()
    if out.is_relative_to(FOLDER/'src'):
        ap.error('Choose an output directory outside src')
    out.mkdir(parents=True,exist_ok=False)
    shutil.copytree(FOLDER/'src',out/'src',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    def step(script,*values):
        subprocess.run([sys.executable,'-B',str(out/'src'/(script+'.py')),*[str(i) for i in values]],check=True,cwd=out)
    step('export',v)
    step('contact',v,'--ignore-face-thickness','0')
    step('recheck',v,'--compare','--out',out/'check'/'glbproof')
    step('verify',v)
    chk=json.loads((out/'check'/f'contact{v:02d}.json').read_bytes())
    if len(chk['components'])!=1 or chk['duplicates'] or chk['coplanar']:
        raise ValueError('Check mechanical contacts and overlaps before delivery')
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    matched={}
    for path in (out/'models'/tag).rglob('*'):
        if path.is_file():
            key=path.relative_to(out)
            reference=FOLDER/key
            matched[key.as_posix()]=reference.is_file() and digest(reference)==digest(path)
    (out/'check'/'same-bytes.json').write_text(json.dumps(matched,indent=2)+'\n',encoding='utf-8')
    print(f'{tag}: static geometry checks passed. Byte-identical masters: {sum(matched.values())}/{len(matched)}')
    print(out)
if __name__=='__main__':run()
