"""Binary protocol: one JSON line in, little-endian uint32 length then WAV out."""
import os, sys, json, struct, threading
from pathlib import Path

# Keep framework diagnostics off the response pipe, including native printf.
wire = os.fdopen(os.dup(sys.stdout.fileno()),'wb',buffering=0)
os.dup2(sys.stderr.fileno(),sys.stdout.fileno())
sys.stdout = sys.stderr
root = Path(__file__).resolve().parent
config = Path(sys.argv[1]).resolve()
cfg = json.loads(config.read_text('utf-8-sig'))
for key in ('voiceRoot', 'onnxPack', 'cpuDeps', 'gpuDeps', 'zhRoot'):
    if cfg.get(key):
        cfg[key] = str((config.parent / cfg[key]).resolve())
# Windows venv launchers can leave a stuck Python child after the parent is
# stopped. Bound time in native code inside the actual worker as well.
def watchdog(seconds):
    timer = threading.Timer(seconds, os._exit, args=(124,))
    timer.daemon = True
    timer.start()
    return timer

mode = sys.argv[2]
extra = mode in ('qwen','irodori')
timer = watchdog(min(cfg['timeoutSeconds'],119) if extra else 44)
if (extra or mode in ('graph','native')) and os.environ.get('CUDA_VISIBLE_DEVICES') in ('','-1'):
    sys.exit(3)
if extra:
    assets = (config.parent / cfg[mode]['root']).resolve()
    os.environ['HF_HUB_CACHE'] = str(assets / 'hub')
    from multi import load
    engine = load(mode, assets, cfg[mode])
else:
    from synthesis import Engine
    engine = Engine(cfg, mode)
timer.cancel()
wire.write(b'RDY1')
for line in sys.stdin.buffer:
    timer = watchdog(cfg['timeoutSeconds'])
    try:
        request = json.loads(line)
        if extra:
            audio = engine.synthesize(request['voice'],request['text'])
        elif isinstance(request, str):
            audio = engine.synthesize(request)
        elif request['voice'] == 'shizuka-zh':
            audio = engine.synthesize(request['text'], mandarin=True)
        else:
            raise ValueError('voice')
    except (ValueError, IndexError, AssertionError, KeyError):
        audio = b''
    finally:
        timer.cancel()
    wire.write(struct.pack('<I',len(audio)))
    if audio:
        wire.write(audio)
