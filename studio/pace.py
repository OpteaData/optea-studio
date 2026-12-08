"""Adds the pauses asked for in script.json to the raw take (cuts fall in the silence between chunks) and writes the
final vo.wav + timings. Re-run it freely: it never calls the voice API.   Usage: python studio/pace.py <reel-dir>
A chunk in script.json is [text, cue] or [text, cue, pause_after_seconds].
script.json may carry "tempo": the whole paced take (voice and pauses) is played that many times faster, pitch kept.
Default 1.1: every reel plays 10 % faster than the natural take (brisk pace was the most repeated review note).
"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
d = sys.argv[1].rstrip("/"); reel = os.path.basename(d)
script = json.load(open(f"{d}/script.json"))
chunks, tempo = script["chunks"], float(script.get("tempo", 1.1))
raw = json.load(open(f"{d}/vo_raw.json"))
a, sr = sf.read(f"{d}/vo_raw.wav")
parts, out, shift, prev = [], [], 0.0, 0
fade = int(0.008 * sr)
for i, c in enumerate(chunks):
    r = raw["chunks"][i]
    out.append({"start": round(r["start"] + shift, 3), "end": round(r["end"] + shift, 3), "text": c[0], "cue": c[1]})
    pause = c[2] if len(c) > 2 else 0
    if pause and i + 1 < len(chunks):
        cut = int((r["end"] + raw["chunks"][i + 1]["start"]) / 2 * sr)
        seg = a[prev:cut].copy(); seg[-fade:] *= np.linspace(1, 0, fade); parts += [seg, np.zeros(int(pause * sr))]
        a[cut:cut + fade] *= np.linspace(0, 1, fade)
        prev = cut; shift += pause
parts.append(a[prev:])
wav = np.concatenate(parts)
total = raw["duration"] + shift
if tempo != 1:
    sf.write(f"{d}/_paced.wav", wav, sr, subtype="PCM_16")
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{d}/_paced.wav", "-af", f"atempo={tempo}", f"{d}/vo.wav"], check=True)
    finally:
        if os.path.exists(f"{d}/_paced.wav"):
            os.remove(f"{d}/_paced.wav")
    for c in out: c["start"], c["end"] = round(c["start"] / tempo, 3), round(c["end"] / tempo, 3)
    total /= tempo
else:
    sf.write(f"{d}/vo.wav", wav, sr, subtype="PCM_16")
vo = {"reel": reel, "tempo": tempo, "duration": round(total, 3), "chunks": out}
if raw.get("draft"): vo["draft"] = True
json.dump(vo, open(f"{d}/vo.json", "w"), ensure_ascii=False, indent=1)
open(f"{d}/vo.js", "w").write("window.VO = " + json.dumps(vo, ensure_ascii=False) + ";\n")
for c in out: print(f"{c['start']:6.2f}-{c['end']:6.2f}  {c['cue'] or '':9} {c['text']}")
print("duration", vo["duration"])
