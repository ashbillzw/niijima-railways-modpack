"""Shizuka GPT-SoVITS v2ProPlus. A worker owns a single engine and processes one job at a time."""
import io
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
import wave
import numpy as np

RATE = 32000
ROOT = Path(__file__).resolve().parent


def segments(text, readings, limit=36):
    text = unicodedata.normalize("NFKC", text).strip()
    if readings:
        pattern = '|'.join(map(re.escape, sorted(readings, key=len, reverse=True)))
        text = re.sub(pattern, lambda m: readings[m[0]], text)
    for line in re.split(r'(?<=[。?!])|[\r\n]+', text):
        line = line.strip()
        while line:
            if len(line) > limit:
                cut = max(line.rfind(c, 10, limit) for c in '、,; ')
                cut = cut + 1 if cut >= 10 else limit
            else:
                cut = len(line)
            piece, line = line[:cut].strip(), line[cut:].strip()
            if any(c.isalnum() for c in piece):
                yield piece if piece[-1] in '。?!、,' else piece + '。'


def pack_wav(parts):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as fp:
        fp.setparams((1, 2, RATE, 0, 'NONE', ''))
        for i, arr in enumerate(parts):
            if i:
                fp.writeframesraw(bytes(2 * int(RATE * 0.18)))
            fp.writeframesraw((np.clip(arr, -1, 1) * 32767).astype('<i2').tobytes())
    return buf.getvalue()


def randoms(seed):
    # Same semantic sampling sequence as the mobile ShizuNavi preset.
    x = seed ^ 0x5DEECE66D
    while True:
        x = (x * 0x5DEECE66D + 11) & ((1 << 48) - 1)
        high = x >> 22
        x = (x * 0x5DEECE66D + 11) & ((1 << 48) - 1)
        yield ((high << 27) + (x >> 21)) / 2**53


class Onnx:
    def __init__(self, cfg, mode):
        voice = Path(cfg['voiceRoot'])
        os.chdir(voice)
        if cfg.get('cpuDeps'):
            sys.path.insert(0, cfg['cpuDeps'])
        sys.path.insert(0, str(voice/'GPT-SoVITS/GPT_SoVITS'))
        if mode == 'hybrid':
            sys.path.insert(0, cfg['gpuDeps'])
            if os.name == 'nt':
                dll = Path(sys.prefix)/'Lib/site-packages/torch/lib'
                os.environ['PATH'] = str(dll) + os.pathsep + os.environ['PATH']
                self.dll = os.add_dll_directory(str(dll))
        import onnxruntime as rt
        from text.cleaner import clean_text
        from text import cleaned_text_to_sequence, japanese
        self.phones = lambda t: cleaned_text_to_sequence(clean_text(t,'ja','v2')[0],'v2')
        pack = Path(cfg['onnxPack'])
        self.ref = json.loads((pack/'ids.json').read_text('utf8'))['ref']
        opts = rt.SessionOptions()
        opts.intra_op_num_threads = cfg['threads']
        opts.inter_op_num_threads = 1
        opts.enable_mem_pattern = False
        opts.add_session_config_entry('session.intra_op.allow_spinning', '0')
        opts.log_severity_level = 3
        def session(name):
            providers = ['CPUExecutionProvider']
            if mode == 'hybrid' and name == 'audio':
                providers.insert(0, 'CUDAExecutionProvider')
            sess = rt.InferenceSession(str(pack/(name+'.onnx')), opts, providers=providers)
            if mode == 'cpu' and sess.get_providers() != providers:
                raise RuntimeError('expected CPUExecutionProvider only')
            if providers[0] not in sess.get_providers():
                raise RuntimeError('provider unavailable')
            return sess
        self.init, self.next, self.wav = map(session, ('init','next','audio'))

    def render(self, text, seed):
        ids = np.array([self.phones(text)], dtype=np.int64)
        if not 1 <= ids.size <= 200:
            raise ValueError('phonemes')
        rand, seen = randoms(seed), set(self.ref)
        r = self.init.run(None, {'ids':ids})
        codes = []
        for n in range(300):
            logits = r[0][0]
            used = list(seen)
            logits[used] = np.where(logits[used]<0, logits[used]*1.35, logits[used]/1.35)
            top = np.argsort(-logits[:1024 if n<11 else 1025], kind='stable')[:15]
            if top[0] == 1024:
                break
            dist = np.cumsum(np.exp((logits[top]-logits[top[0]]).astype(float)))
            tok = int(top[np.searchsorted(dist, next(rand)*dist[-1])])
            if tok == 1024:
                break
            codes.append(tok)
            seen.add(tok)
            inputs = {'k'+str(i):v for i,v in enumerate(r[1:])}
            inputs.update(tok=np.array([[tok]],dtype=np.int64),pos=np.array([len(self.ref)+n],dtype=np.int64))
            r = self.next.run(None, inputs)
        else:
            raise ValueError('duration')
        return self.wav.run(None, {'ids':ids,'codes':np.array([[codes]],dtype=np.int64)})[0]


class Native:
    def __init__(self, cfg, mode):
        sys.path.insert(0,cfg['voiceRoot'])
        import speak as s
        if s.DEV != 'cuda':
            raise RuntimeError('requires CUDA')
        s.torch.set_num_threads(cfg['threads'])
        s.setup()
        self.s = s
        self.decoder = None
        if mode == 'graph':
            from graph import GraphDecoder
            with s.torch.no_grad():
                self.decoder = GraphDecoder(s)

    def render(self, text, seed):
        if self.decoder is None:
            return self.s.segment(text,seed)
        with self.s.torch.no_grad():
            return self.decoder.render(self.s.phones(text), seed)


class Engine:
    def __init__(self, cfg, mode):
        self.readings = cfg['readings']
        self.backend = (Onnx if mode in ('cpu','hybrid') else Native)(cfg,mode)
        self.cfg = cfg
        self.zh = None

    def render_zh(self, text, seed):
        with self.backend.s.torch.no_grad():
            ids, features = self.zh.encode(text)
            return self.backend.decoder.render(ids, seed, features)

    def synthesize(self, text, mandarin=False):
        if mandarin:
            if not getattr(self.backend, 'decoder', None) or not self.cfg.get('zhRoot'):
                raise RuntimeError('Mandarin requires graph and zhRoot')
            if self.zh is None:
                from mandarin import Mandarin
                self.zh = Mandarin(self.cfg, self.backend.s)
            pieces = list(segments(self.zh.normalize(text), {}, limit=24))
            render = self.render_zh
        else:
            pieces = list(segments(text, self.readings))
            render = self.backend.render
        if not 1 <= len(pieces) <= 32:
            raise ValueError('segments')
        parts = []
        total = 0
        for part in pieces:
            a = render(part,312)
            if len(a) < len(part)*RATE*.075:
                retry = render(part,42)
                if len(retry) > len(a):
                    a = retry
            peak = np.max(np.abs(a))
            if not np.isfinite(peak) or peak < .001:
                raise ValueError('waveform')
            total += len(a)
            if total > RATE*120:
                raise ValueError('duration')
            parts.append(a*(.88/peak))
        return pack_wav(parts)
