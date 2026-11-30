"""One-take ElevenLabs voice-over with character timestamps for a reel.

Usage: python studio/tts.py <reel-dir> [stability] [--draft]
Reads <reel-dir>/script.json -> {"chunks": [["text sent to the voice", "cueName or null", pause_after_s?], ...]}
Writes <reel-dir>/vo_raw.* (the take as generated) and then runs studio/pace.py, which adds the pauses asked for
in script.json and writes vo.wav, vo.json and vo.js (chunk timings; cues drive the scenes).

Settings (.env): ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID, ELEVENLABS_MODEL_ID (default eleven_multilingual_v2).
A reel may use another voice with "voice" in script.json. The key is never printed or written anywhere.
Every real take spends character quota: regenerate only when the text or the voice changed.

--draft: no API call. Writes a silent take with timings estimated from the text length, so the picture can be laid
out and reviewed on contact sheets before spending quota. The build marks the result as a draft.
"""
import base64, json, subprocess, sys, urllib.request, urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.config import env  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
draft = "--draft" in sys.argv
d = Path(args[0])
stability = float(args[1]) if len(args) > 1 else 0.5
script = json.load(open(d / "script.json"))
chunks = script["chunks"]
text = " ".join(c[0] for c in chunks)   # a chunk is [text, cue] or [text, cue, pause_after_seconds]

if draft:
    CPS, GAP, SR = 15.5, 0.12, 48000   # characters per second of a natural Spanish take; gap between chunks
    out, t = [], 0.0
    for c in chunks:
        dur = max(0.6, len(c[0]) / CPS)
        out.append({"start": round(t, 3), "end": round(t + dur, 3)})
        t += dur + GAP
    total = round(t - GAP, 3)
    import numpy as np, soundfile as sf
    sf.write(d / "vo_raw.wav", np.zeros(int(total * SR)), SR, subtype="PCM_16")
    json.dump({"duration": total, "chunks": out, "draft": True}, open(d / "vo_raw.json", "w"))
    print("DRAFT take (silent, estimated timings) | duration", total, "| chars", len(text))
else:
    VOICE = script.get("voice") or env("ELEVENLABS_VOICE_ID")
    MODEL = env("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
    key = env("ELEVENLABS_API_KEY")
    assert key, "ELEVENLABS_API_KEY is not set (.env)"
    assert VOICE, "ELEVENLABS_VOICE_ID is not set (.env) and script.json has no \"voice\""
    body = {"text": text, "model_id": MODEL,
            "voice_settings": {"stability": stability, "similarity_boost": 0.8, "style": 0.0, "use_speaker_boost": True}}
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps(body).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        res = json.load(urllib.request.urlopen(req, timeout=240))
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode()[:400]); sys.exit(1)

    open(d / "vo_raw.mp3", "wb").write(base64.b64decode(res["audio_base64"]))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(d / "vo_raw.mp3"), "-ar", "48000", "-ac", "1", str(d / "vo_raw.wav")], check=True)
    al = res["alignment"]
    st, en = al["character_start_times_seconds"], al["character_end_times_seconds"]
    assert "".join(al["characters"]) == text, "alignment text differs from input"
    out, pos = [], 0
    for c in chunks:
        tts = c[0]
        a, b = pos, pos + len(tts) - 1
        out.append({"start": round(st[a], 3), "end": round(en[b], 3)})
        pos += len(tts) + 1
    json.dump({"duration": round(en[-1], 3), "chunks": out}, open(d / "vo_raw.json", "w"))
    print("raw duration", round(en[-1], 2), "| chars", len(text))

subprocess.run([sys.executable, str(Path(__file__).with_name("pace.py")), str(d)], check=True)
