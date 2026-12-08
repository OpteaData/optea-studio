"""Transcribes a reel's voice-over with Whisper (local, CPU) to catch mispronunciations before it goes into the video.
Usage: python studio/check.py <reel-dir>
Language: STUDIO_LANGUAGE (default es); model size: STUDIO_WHISPER_MODEL (default small).
Whisper normalises stutters: a clean transcript is not proof that the take is clean. Listen to the closing words.
"""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.config import env, LANGUAGE  # noqa: E402
import soundfile as sf
from faster_whisper import WhisperModel
d = sys.argv[1].rstrip("/")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{d}/vo_raw.wav", "-ar", "16000", "-ac", "1", f"{d}/_asr.wav"], check=True)
try:
    audio, _ = sf.read(f"{d}/_asr.wav", dtype="float32")
finally:
    Path(f"{d}/_asr.wav").unlink(missing_ok=True)
m = WhisperModel(env("STUDIO_WHISPER_MODEL", "small"), device="cpu", compute_type="int8")
segs, _ = m.transcribe(audio, language=LANGUAGE, word_timestamps=True, beam_size=5)
tail = []
for s in segs:
    tail += [(w.start, w.word.strip()) for w in s.words]
    print(f"{s.start:6.2f}-{s.end:6.2f} {s.text.strip()}")
    low = [f"{w.word.strip()}({w.probability:.2f})" for w in s.words if w.probability < 0.5]
    if low: print("        low confidence:", " ".join(low))
print("closing words:", " ".join(w for t, w in tail if t > tail[-1][0] - 2.5))   # a stutter in the closing line shows up here as repeated or extra words
