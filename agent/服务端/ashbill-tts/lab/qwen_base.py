"""Load the local Qwen3-TTS Base backend in an isolated process. No speech or API."""
import argparse
import json
import os
import sys
import time
from pathlib import Path


def load(root, *, fast=False):
    os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', TRANSFORMERS_OFFLINE='1')
    path = root.resolve() / 'base-1.7b'
    config = json.loads((path / 'config.json').read_text(encoding='utf8'))
    if config['tts_model_type'] != 'base' or config['tts_model_size'] != '1b7':
        raise ValueError('Expected Qwen3-TTS Base 1.7B')
    import torch
    if fast:
        sys.path.insert(0, str(path.parent / 'fastpkg'))
        from faster_qwen3_tts import FasterQwen3TTS
        return FasterQwen3TTS.from_pretrained(
            str(path), device='cuda', dtype=torch.bfloat16, attn_implementation='sdpa')
    from qwen_tts import Qwen3TTSModel
    return Qwen3TTSModel.from_pretrained(
        str(path), device_map='cuda:0', dtype=torch.bfloat16,
        attn_implementation='sdpa', local_files_only=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--fast', action='store_true')
    args = parser.parse_args()
    import torch
    torch.set_num_threads(2)
    start = time.monotonic()
    engine = load(args.root, fast=args.fast)
    model = engine.model if args.fast else engine
    raw = model.model
    if raw.tts_model_type != 'base' or raw.speech_tokenizer is None or raw.speaker_encoder is None:
        raise RuntimeError('Incomplete Base model')
    if not all(next(m.parameters()).is_cuda for m in (raw.speaker_encoder, raw.talker)):
        raise RuntimeError('Expected CUDA')
    loaded = time.monotonic()
    inputs = model.processor(text=['测试', 'test', 'テスト'], padding=True, return_tensors='pt')
    if inputs.input_ids.size(0) != 3:
        raise RuntimeError('Tokenizer batch size')
    if args.fast:
        with torch.inference_mode():
            engine.warmup(prefill_len=48)
    torch.cuda.synchronize()
    print(json.dumps(dict(backend='fast' if args.fast else 'official', model_type=raw.tts_model_type,
                          languages=raw.get_supported_languages(), tokens=list(inputs.input_ids.shape),
                          load_s=round(loaded-start, 2), total_s=round(time.monotonic()-start, 2),
                          peak_allocated_mib=round(torch.cuda.max_memory_allocated()/2**20),
                          peak_reserved_mib=round(torch.cuda.max_memory_reserved()/2**20))))


if __name__ == '__main__':
    main()

