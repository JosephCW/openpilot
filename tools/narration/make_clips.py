#!/usr/bin/env python3
"""Render the drive-narration voice clips on the comma with Piper.

Run once on the comma while it's online. It fetches Piper and its LibriTTS voice (~80 MB) into /data/voice,
then writes openpilot/selfdrive/assets/sounds/narration/<voice>/<clip>.wav (mono, 16-bit, 22.05 kHz) and the
shared chime. Until it runs, the narrator plays a chime in place of each line (nothing is ever silent).

  cd /data/openpilot && python3 tools/narration/make_clips.py              # make the clips not there yet
  cd /data/openpilot && python3 tools/narration/make_clips.py --force      # remake them all
  cd /data/openpilot && python3 tools/narration/make_clips.py --voice voice_a   # just one voice

The voices are Piper's LibriTTS voice (CC BY 4.0), one speaker each (narration_text.VOICES). No reboot needed:
soundd picks the clips up the next time a line plays. Nothing here touches driving.
"""
import argparse
import importlib.util
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "openpilot" / "selfdrive" / "assets" / "sounds" / "narration"
TEXT_PY = ROOT / "openpilot" / "selfdrive" / "ui" / "narration_text.py"

PIPER_DIR = Path("/data/voice/piper")
PYLIB = Path("/data/voice/pylib")  # piper-tts goes here: the comma's Python (/usr/local/venv) is read-only
MODEL = "en_US-libritts_r-medium.onnx"
MODEL_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/libritts_r/medium/"
RATE = 22050
PEAK = 29162  # int16 peak the clips are normalized to
SILENCE = 300  # |sample| below this at the ends is trimmed
EDGE_S = 0.02  # kept around the speech


def load_text_module():
  """Load narration_text.py directly, so this script doesn't need the UI package importable."""
  spec = importlib.util.spec_from_file_location("narration_text", str(TEXT_PY))
  mod = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(mod)
  return mod


def ensure_piper(lib: Path = PYLIB):
  """piper-tts from /data/voice/pylib, installed there the first time (its deps onnxruntime and numpy are the comma's)."""
  if str(lib) not in sys.path:
    sys.path.insert(0, str(lib))
  try:
    import piper  # noqa: F401
  except ImportError:
    print(f"installing piper-tts into {lib} ...")
    lib.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-deps", "--target", str(lib), "piper-tts", "pathvalidate"],
                   check=True)
    import importlib as _il
    _il.invalidate_caches()


def ensure_model(d: Path) -> Path:
  d.mkdir(parents=True, exist_ok=True)
  for f in (MODEL, MODEL + ".json"):
    out = d / f
    if not out.exists() or out.stat().st_size == 0:
      print(f"downloading {f} ...")
      tmp = out.with_suffix(out.suffix + ".part")
      urllib.request.urlretrieve(MODEL_URL + f, tmp)
      tmp.replace(out)
  return d / MODEL


def finish(x: np.ndarray, rate: int) -> np.ndarray:
  """Float/int audio -> the narrator's format: RATE, ends trimmed, peak at PEAK, int16."""
  x = np.asarray(x, dtype=np.float64)
  if rate != RATE and len(x):
    n = int(round(len(x) * RATE / rate))
    x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
  peak = np.max(np.abs(x)) if len(x) else 0.0
  if peak <= 0:
    return np.zeros(0, dtype=np.int16)
  x = x * (PEAK / peak)
  loud = np.flatnonzero(np.abs(x) >= SILENCE)
  if len(loud):
    edge = int(EDGE_S * RATE)
    x = x[max(0, loud[0] - edge):loud[-1] + 1 + edge]
  return np.clip(np.round(x), -32768, 32767).astype(np.int16)


def make_chime() -> np.ndarray:
  """Soft two-note chime (G5 then C6, rising), bell-like decay, ~0.75 s, peak ~40% of the voice clips."""
  t = np.arange(int(0.75 * RATE)) / RATE
  out = np.zeros_like(t)
  for start, freq in ((0.0, 783.99), (0.16, 1046.5)):
    u = np.clip(t - start, 0, None)
    on = t >= start
    attack = np.minimum(u / 0.008, 1.0)  # no click
    tone = np.sin(2 * np.pi * freq * u) + 0.25 * np.sin(2 * np.pi * 2 * freq * u) * np.exp(-u * 9)
    out += on * attack * np.exp(-u * 5.5) * tone
  out *= np.minimum(1.0, (t[-1] - t) / 0.05)  # fade the tail to silence
  return (out / np.abs(out).max() * 0.36 * 32767).astype(np.int16)


def write_wav(path: Path, x: np.ndarray) -> None:
  tmp = path.with_suffix(".tmp")
  with wave.open(str(tmp), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(x.tobytes())
  tmp.replace(path)


def synth(voice, text: str, speaker_id: int) -> tuple[np.ndarray, int]:
  from piper import SynthesisConfig
  chunks = list(voice.synthesize(text, syn_config=SynthesisConfig(speaker_id=speaker_id)))
  rate = chunks[0].sample_rate if chunks else RATE
  x = np.concatenate([c.audio_float_array for c in chunks]) if chunks else np.zeros(0)
  return x, rate


def speaker_index(cfg: dict, speaker: int) -> int | None:
  m = cfg.get("speaker_id_map") or {}
  if str(speaker) in m:
    return int(m[str(speaker)])
  return speaker if 0 <= speaker < int(cfg.get("num_speakers", 0)) else None


def main() -> None:
  import json
  ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  ap.add_argument("--force", action="store_true", help="remake clips that are already there")
  ap.add_argument("--voice", action="append", help="only these voice dirs (default: all)")
  args = ap.parse_args()

  text = load_text_module()
  OUT_DIR.mkdir(parents=True, exist_ok=True)
  write_wav(OUT_DIR / text.CHIME_FILE, make_chime())  # deterministic, cheap: always refreshed

  texts = text.all_clip_texts()
  jobs = []
  for vdir, _label, _speaker in text.VOICES:
    if args.voice and vdir not in args.voice:
      continue
    for line in texts:
      path = OUT_DIR / vdir / f"{text.clip_name(line)}.wav"
      if args.force or not path.exists():
        jobs.append((vdir, line, path))
  if not jobs:
    print("all narration clips are there (chime refreshed)")
    return

  ensure_piper()
  from piper import PiperVoice
  model = ensure_model(PIPER_DIR)
  cfg = json.loads(Path(str(model) + ".json").read_text())
  voice = PiperVoice.load(str(model))
  sids = {d: speaker_index(cfg, spk) for d, _label, spk in text.VOICES}
  for i, (vdir, line, path) in enumerate(jobs, 1):
    if sids[vdir] is None:
      print(f"skipped {vdir}: its speaker isn't in the model")
      continue
    x, rate = synth(voice, line, sids[vdir])
    path.parent.mkdir(parents=True, exist_ok=True)
    write_wav(path, finish(x, rate))
    print(f"[{i}/{len(jobs)}] {vdir}/{path.name}  \"{line}\"")
  print("done: the narrator speaks in its own voice now (no reboot needed)")


if __name__ == "__main__":
  main()
