#!/usr/bin/env python3
"""Render raw ACE-Step 1.5 takes on CPU (turbo DiT, no planner LM).

usage: ACESTEP_HOME=<dir> <venv>/bin/python gen.py <jobs.json> <out_dir>
<dir> holds `code/` (git clone of ACE-Step-1.5) and `ckpt/` (acestep-v15-turbo, vae, Qwen3-Embedding-0.6B).
jobs.json: [{"id", "prompt", "bpm", "seconds", "seed"}]; existing takes are skipped.
Nothing is downloaded here: the library's auto-download (which would also fetch the planner LM) is disabled, and the
only remote code that runs is the model code of the ACE-Step repository itself (copied over the checkpoint's .py).
"""
import json
import os
import sys
import time
from pathlib import Path

HOME = Path(os.environ['ACESTEP_HOME']).resolve()
sys.path.insert(0, str(HOME / 'code'))
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', ACESTEP_CHECKPOINTS_DIR=str(HOME / 'ckpt'),
                  TOKENIZERS_PARALLELISM='false')

import soundfile as sf
import torch

from acestep.handler import AceStepHandler

THREADS = int(os.environ.get('THREADS', '3'))
torch.set_num_threads(THREADS)

# float32 would need ~13 GB; bfloat16 halves that and uses AMX / AVX-512-BF16 when the CPU has it
_load = AceStepHandler._load_main_model_from_checkpoint


def _load_bf16(self, **kw):
    self.dtype = torch.bfloat16
    return _load(self, **kw)


_decode = AceStepHandler.tiled_decode


def _decode_fast(self, latents, chunk_size=None, overlap=64, offload_wav_to_cpu=None):
    # longer windows, shorter overlap: half the VAE work; on a shared 4-core box 2 threads beat 4
    torch.set_num_threads(min(2, THREADS))
    try:
        return _decode(self, latents, chunk_size=512, overlap=32, offload_wav_to_cpu=offload_wav_to_cpu)
    finally:
        torch.set_num_threads(THREADS)


AceStepHandler.tiled_decode = _decode_fast
AceStepHandler._load_main_model_from_checkpoint = _load_bf16
AceStepHandler._ensure_models_present = lambda self, **kw: None


def main():
    jobs = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    jobs = [j for j in jobs if not (out / f"{j['id']}.wav").exists()]
    if not jobs:
        return
    t = time.time()
    h = AceStepHandler()
    status, ok = h.initialize_service(project_root=str(HOME), config_path='acestep-v15-turbo', device='cpu',
                                      use_mlx_dit=False)
    if not ok:
        sys.exit(status)
    print(f'loaded in {time.time() - t:.0f} s', flush=True)
    for j in jobs:
        if (out / f"{j['id']}.wav").exists():
            continue
        t = time.time()
        res = h.generate_music(captions=j['prompt'], lyrics='[Instrumental]', bpm=j['bpm'], time_signature='4',
                               vocal_language='unknown', inference_steps=j.get('steps', 8), shift=3.0,
                               audio_duration=j['seconds'], batch_size=1, use_random_seed=False, seed=j['seed'], dcw_enabled=False)
        if not res.get('success'):
            print('FAIL', j['id'], res.get('error'), flush=True)
            continue
        a = res['audios'][0]
        x = a['tensor'].float().cpu().numpy()
        sf.write(out / f"{j['id']}.wav", x.T, a['sample_rate'], subtype='FLOAT')
        print(f"{j['id']}: {j['seconds']} s audio in {time.time() - t:.0f} s", flush=True)


if __name__ == '__main__':
    main()
