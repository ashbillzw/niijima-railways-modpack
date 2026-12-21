"""Local-only GPU workers. One loaded model per worker process."""
import io
import os
import re
import sys
import wave

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
import torch
import torchaudio


def wav32(parts):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as out:
        out.setparams((1, 2, 32000, 0, 'NONE', ''))
        for samples, rate in parts:
            audio = torch.as_tensor(samples).detach().flatten().to('cpu', torch.float32)
            if not audio.numel() or not torch.isfinite(audio).all():
                raise ValueError('invalid audio')
            if rate != 32000:
                audio = torchaudio.functional.resample(audio, rate, 32000)
            if out.tell() + audio.numel() > 32000 * 135:
                raise ValueError('audio too long')
            out.writeframesraw((audio.clamp(-1, 1) * 32767).round().short().numpy().tobytes())
    return buf.getvalue()


def segments(text, limit):
    while len(text) > limit:
        ends = [m.end() for m in re.finditer(r'[。！？!?.,，、\n]', text[:limit])]
        cut = ends[-1] if ends else text.rfind(' ', 0, limit)
        if cut < 1:
            cut = limit
        yield text[:cut]
        text = text[cut:].strip()
    if text:
        yield text


class Qwen:
    languages = dict(zh='Chinese', en='English', ja='Japanese', ko='Korean', ru='Russian')

    def __init__(self, root, *, fast=False):
        if fast:
            sys.path.insert(0, str(root / 'fastpkg'))
            from faster_qwen3_tts import FasterQwen3TTS
            self.model = FasterQwen3TTS.from_pretrained(
                str(root / 'model'), device='cuda', dtype=torch.bfloat16,
                attn_implementation='sdpa')
            return
        from qwen_tts import Qwen3TTSModel
        self.model = Qwen3TTSModel.from_pretrained(
            str(root / 'model'), device_map='cuda:0', dtype=torch.bfloat16,
            attn_implementation='sdpa', local_files_only=True)

    def generate(self, speaker, language, text):
        for part in segments(text, 120):
            waves, rate = self.model.generate_custom_voice(
                text=part, language=self.languages[language], speaker=speaker,
                max_new_tokens=1024)
            # The graph backend returns a single silent sample if it emits no tokens.
            if len(waves[0]) <= 1:
                raise ValueError('no speech tokens')
            yield waves[0], rate

    def synthesize(self, voice, text):
        name, language = voice.removeprefix('qwen-').rsplit('-', 1)
        return wav32(self.generate(name.replace('-', '_'), language, text))


class Irodori:
    def __init__(self, root, *, batch_size=1, steps=None):
        if batch_size not in (1, 2):
            raise ValueError('invalid Irodori batch size')
        self.batch_size = batch_size
        self.steps = steps
        sys.path.insert(0, str(root / 'Irodori-TTS-4'))
        from irodori_tts.inference_runtime import InferenceRuntime, RuntimeKey, SamplingRequest
        self.request = SamplingRequest
        self.root = root
        self.runtime = InferenceRuntime.from_key(RuntimeKey(
            checkpoint=str(root / 'model/model.safetensors'), model_device='cuda',
            model_precision='bf16', codec_device='cuda', codec_repo=str(root / 'codec/weights.pth')))
        if not self.runtime.watermarker.ready:
            raise RuntimeError('SilentCipher unavailable')

    def generate(self, actor, text):
        # Batch only segments of this utterance, in order and with the same LoRA.
        requests = [self.request(text=part, ref_wav=str(actor / 'reference.wav'),
                                 lora_adapter=str(actor), num_steps=self.steps)
                    for part in segments(text, 75)]
        for start in range(0, len(requests), self.batch_size):
            batch = requests[start:start + self.batch_size]
            for result in self.runtime.synthesize_batch(batch):
                yield result.audio, result.sample_rate

    def synthesize(self, voice, text):
        _, name, lang = voice.split('-')
        if lang != 'ja' or not name.isalpha():
            raise ValueError('voice')
        return wav32(self.generate(self.root / name, text))


def load(mode, root, settings):
    torch.set_num_threads(2)
    if mode == 'qwen':
        return Qwen(root, fast=settings.get('fast', False))
    return Irodori(root, batch_size=settings.get('batchSize', 1), steps=settings.get('steps'))
