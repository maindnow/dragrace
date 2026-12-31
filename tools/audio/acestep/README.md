# Soundtrack with ACE-Step 1.5

The five music tracks in `public/assets/audio/music` are generated with **ACE-Step 1.5** and mastered by `post.py`.

| | |
|---|---|
| Code | https://github.com/ace-step/ACE-Step-1.5, commit `2e59c9d`, MIT |
| Weights | https://huggingface.co/ACE-Step/Ace-Step1.5 (now `ACE-Music/Ace-Step1.5`), MIT |
| Models used | `acestep-v15-turbo` (DiT), `vae`, `Qwen3-Embedding-0.6B`; no planner LM |
| Settings | 8 steps, shift 3.0, ODE, lyrics `[Instrumental]`, 104 s per take, CPU (DiT bfloat16, VAE float32) |

## Prompts and seeds

`jobs.json` holds every take (prompt, bpm, length, seed; seeds 402, 1402, 2402). `report.json` says which take is
shipped, where the loop was cut and what was measured. Tracks were chosen by measurement and spectrograms only
(tempo, beat-grid drift, clipping, spectral balance, quiet gaps, clicks). **Nobody has listened to them yet.**

## Rebuild

Python 3.12, about 15 GB RAM, about 14 GB disk outside the repo. One take took 4–9 min on 4 shared CPU cores.

```sh
export ACESTEP_HOME=/some/dir/outside/the/repo
git clone https://github.com/ace-step/ACE-Step-1.5 $ACESTEP_HOME/code     # then: git checkout 2e59c9d
python3.12 -m venv $ACESTEP_HOME/venv && . $ACESTEP_HOME/venv/bin/activate
pip install torch==2.10.0 torchaudio==2.10.0 "transformers>=4.51,<4.58" "diffusers>=0.37" accelerate einops \
    loguru numpy scipy soundfile safetensors vector-quantize-pytorch pytorch-wavelets==1.3.0 PyWavelets
# weights: acestep-v15-turbo/, vae/, Qwen3-Embedding-0.6B/ and config.json from the model page -> $ACESTEP_HOME/ckpt
python gen.py jobs.json $ACESTEP_HOME/raw
python post.py build $ACESTEP_HOME/raw        # add take ids to overrule the automatic choice
```

`post.py` cuts a whole number of bars (75–100 s), crossfades one beat into the loop start, sets −14 LUFS with a true
peak ≤ −1.5 dBFS, encodes Opus 128 kbps with 0.5 s periodic padding and writes `loopStart`/`loopEnd` to the manifest.

## Fallback

`old/` holds the earlier procedural tracks and manifest (not shipped). `../build.py` (`all` or `music`) would
**overwrite** the ACE-Step files with those procedural tracks; use `../build.py sfx` for sound effects.
