"""Build a private CPU bundle. Do not include API keys, logs or Windows environments."""
import json,tarfile
from pathlib import Path

root=Path(__file__).resolve().parents[1]
cfg=json.loads((root/'config.local.json').read_text('utf-8-sig'))
pack=root/cfg['onnxPack']
voice=root/cfg['voiceRoot']/'GPT-SoVITS'
output=root/'var'/'shizuka-cpu.tar'
with tarfile.open(output,'w',dereference=True) as tf:
    def add(src,name):
        if not src.is_file():
            raise FileNotFoundError(src)
        tf.add(src,arcname=name,recursive=False)
    for fn in ['server.mjs','runtime.mjs','voices.mjs','relay.mjs','worker.py','synthesis.py','lab/bench.py','lab/linux_sample.py','requirements-cpu.txt']:
        add(root/fn,fn)
    for wheel in sorted((root/'var/wheels').glob('*.whl')): add(wheel,'wheels/'+wheel.name)
    add(root/'config.linux.json','config.local.json')
    for fn in ['init.onnx','next.onnx','audio.onnx','ids.json']:
        add(pack/fn,'models/'+fn)
    for fn in ['LICENSE',*['GPT_SoVITS/text/'+f for f in ['__init__.py','cleaner.py','symbols.py','symbols2.py','japanese.py','ja_userdic/user.dict']]]:
        add(voice/fn,'voice/GPT-SoVITS/'+fn)
print(output,output.stat().st_size)
