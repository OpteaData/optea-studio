"""Stereo soundtrack for a reel: one-take voice at OFF seconds + an original music bed, ducked under the voice.

Usage: python studio/mix.py <reel-dir> <duration> [variant=0] [music_gain=0.40]
The bed is composed here (plucked arpeggio, bass, soft pad, light pulse; Am-F-C-G family) — no third-party material.
`variant` changes key, tempo and arpeggio shape so the reels of a batch do not all sound identical.
Optional in script.json (punchier reels): "punch": true -> faster bed, kick on every beat, no fade-in;
"hits": [[cue, offset_s], ...] -> an impact (with a short whoosh before it) at VO cue time + offset. Same formula as
the HITS constant of the reel page, so picture and sound land together.
Also opt-in: "bpm": n overrides the tempo; "roll": [[cue, offset_s, length_s], ...] a snare
roll that builds up over length_s; "applause": [[cue, offset_s, length_s], ...] a synthesized crowd clapping.
"""
import json
import sys
import numpy as np, soundfile as sf

SR, OFF = 48000, 0.3
d = sys.argv[1].rstrip("/")
DUR = float(sys.argv[2])
VAR = int(sys.argv[3]) if len(sys.argv) > 3 else 0
MUSIC_GAIN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.40
TRANSPOSE = [0, -2, 3, -4, 2][VAR % 5]
BPM = [96, 92, 100, 88, 104][VAR % 5]
SCRIPT = json.load(open(f"{d}/script.json"))
PUNCH = bool(SCRIPT.get("punch"))
if PUNCH: BPM = 112
BPM = SCRIPT.get("bpm", BPM)
ROT = VAR % 3                                  # rotates the arpeggio pattern
n = int(SR * DUR)
t = np.arange(n) / SR
rng = np.random.default_rng(7 + VAR)

a, sr = sf.read(f"{d}/vo.wav")
assert sr == SR and a.ndim == 1
vo = np.zeros(n); s = int(OFF * SR); vo[s:s + len(a)] = a[: n - s]
peak_vo = np.max(np.abs(vo))
vo = vo / peak_vo * 0.9 if peak_vo > 1e-3 else np.zeros(n)   # a --draft take is silent: never amplify its noise floor

BEAT = 60 / BPM
def hz(m): return 440.0 * 2 ** ((m + TRANSPOSE - 69) / 12)
def add(buf, x, at):
    s = int(at * SR)
    if s >= n: return
    x = x[: n - s]; buf[s:s + len(x)] += x
def pluck(m, dur=1.1, vel=1.0):
    tt = np.arange(int(dur * SR)) / SR; f = hz(m)
    x = (np.sin(2*np.pi*f*tt) * np.exp(-tt*3.2) + 0.45*np.sin(2*np.pi*2*f*tt) * np.exp(-tt*5.5)
         + 0.18*np.sin(2*np.pi*3*f*tt) * np.exp(-tt*9) + 0.10*np.sin(2*np.pi*4.01*f*tt) * np.exp(-tt*14))
    return x * np.minimum(1, tt/0.004) * vel
def bass(m, dur=1.2):
    tt = np.arange(int(dur * SR)) / SR; f = hz(m)
    x = np.sin(2*np.pi*f*tt) + 0.3*np.sin(2*np.pi*2*f*tt) * np.exp(-tt*4)
    return x * np.minimum(1, tt/0.01) * np.exp(-tt*1.6)
def kick():
    tt = np.arange(int(0.28 * SR)) / SR
    f = 46 + 70*np.exp(-tt*28)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-tt*13)
def shaker(vel):
    tt = np.arange(int(0.07 * SR)) / SR
    x = np.diff(rng.standard_normal(len(tt)), prepend=0)
    return x * np.exp(-tt*60) * vel
def pad(notes, dur):
    tt = np.arange(int(dur * SR)) / SR; x = np.zeros(len(tt))
    for j, m in enumerate(notes):
        for det in (-0.4, 0.4):
            x += np.sin(2*np.pi*(hz(m)+det)*tt + j*1.3)
    return x * np.minimum(1, tt/0.9) * np.minimum(1, (dur - tt)/0.9) / len(notes)

CHORDS = [
    dict(root=45, arp=[57, 64, 69, 71, 72, 71, 69, 64], pad=[57, 60, 64, 71]),
    dict(root=41, arp=[57, 60, 65, 69, 72, 69, 65, 60], pad=[53, 57, 60, 64]),
    dict(root=48, arp=[55, 60, 64, 67, 74, 67, 64, 60], pad=[55, 60, 64, 62]),
    dict(root=43, arp=[55, 59, 62, 67, 71, 67, 62, 59], pad=[55, 59, 62, 67]),
]
L = np.zeros(n); R = np.zeros(n); mono = np.zeros(n)
bars = int(np.ceil(DUR / (4 * BEAT)))
for bar in range(bars):
    ch = CHORDS[(bar // 2) % 4]; b0 = bar * 4 * BEAT
    arp = ch["arp"][ROT:] + ch["arp"][:ROT]
    if bar % 2 == 0:
        add(mono, pad(ch["pad"], 8*BEAT + 0.9) * 0.22, max(0, b0 - 0.45))
    add(mono, bass(ch["root"]) * 0.50, b0); add(mono, bass(ch["root"]) * 0.32, b0 + 2.5 * BEAT)
    if PUNCH:
        for k in range(4): add(mono, kick() * (0.50 if k % 2 == 0 else 0.40), b0 + k * BEAT)
    elif bar > 0:
        add(mono, kick() * 0.42, b0); add(mono, kick() * 0.30, b0 + 2 * BEAT)
    for k in range(8):
        at = b0 + k * BEAT / 2 + (0.012 if k % 2 else 0)
        vel = (0.95 if k % 4 == 0 else 0.62) * (0.9 + 0.2 * rng.random())
        x = pluck(arp[k], vel=vel) * 0.34
        add(L if k % 2 == 0 else R, x * 0.8, at); add(R if k % 2 == 0 else L, x * 0.35, at)
        if (bar > 0 or PUNCH) and k % 2 == 1:
            add(mono, shaker(0.05), at)

def reverb(x, secs=1.6, seed=1):
    r = np.random.default_rng(seed); m = int(secs * SR)
    ir = r.standard_normal(m) * np.exp(-np.arange(m) / SR * 4.2); ir[:int(0.012*SR)] = 0
    N = 1 << int(np.ceil(np.log2(len(x) + m)))
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[: len(x)]
    return y / (np.max(np.abs(y)) + 1e-9)

music = np.stack([L + mono, R + mono], axis=1)
peak = np.max(np.abs(music))
for c in (0, 1):
    music[:, c] = music[:, c] / peak + 0.22 * reverb(music[:, c], seed=c + 1)
music /= np.max(np.abs(music))
env = np.minimum(1, t / (0.02 if PUNCH else 0.4)) * np.minimum(1, (DUR - t) / 1.6)
w = int(0.3 * SR)
level = np.convolve(np.abs(vo), np.ones(w) / w, mode="same")
duck = 1 - 0.45 * np.clip(level / 0.04, 0, 1)
music *= (env * duck * MUSIC_GAIN)[:, None]
# impacts: sub boom + noise crack, preceded by a rising noise whoosh; not ducked
VOJ = json.load(open(f"{d}/vo.json"))
CUE = {c["cue"]: c["start"] + OFF for c in VOJ["chunks"] if c["cue"]}
fx = np.zeros(n)
def lowpass(x, k): return np.convolve(x, np.ones(k) / k, mode="same")
for cue_name, off in SCRIPT.get("hits", []):
    at = CUE[cue_name] + off
    tt = np.arange(int(0.9 * SR)) / SR
    boom = np.sin(2*np.pi*np.cumsum(38 + 90*np.exp(-tt*18))/SR) * np.exp(-tt*5.5)
    crack = lowpass(rng.standard_normal(len(tt)), 6) * np.exp(-tt*38) * 0.5
    add(fx, (boom + crack) * 0.55, at)
    wl = int(0.38 * SR); wt = np.arange(wl) / wl
    whoosh = lowpass(rng.standard_normal(wl), 10) * wt**2.2 * 0.22
    add(fx, whoosh, max(0, at - 0.38))
def bandpass(x, lo, hi): return lowpass(x, lo) - lowpass(x, hi)   # box filters: lo/hi are kernel lengths
for cue_name, off, length in SCRIPT.get("roll", []):
    at = CUE[cue_name] + off
    k = 0
    while k / 22 < length:                       # 22 strokes per second, crescendo
        tt = np.arange(int(0.09 * SR)) / SR
        stroke = bandpass(rng.standard_normal(len(tt)), 3, 14) * np.exp(-tt * 45)
        add(fx, stroke * (0.10 + 0.32 * (k / 22 / length) ** 1.6), at + k / 22 + rng.uniform(-0.004, 0.004))
        k += 1
clapL, clapR = np.zeros(n), np.zeros(n)
for cue_name, off, length in SCRIPT.get("applause", []):
    at = CUE[cue_name] + off
    nclaps = int(length * 60)
    for _ in range(nclaps):
        u = rng.uniform(0, length)
        g = min(1, u / 0.35) * min(1, (length - u) / 0.9)
        tt = np.arange(int(0.05 * SR)) / SR
        c = bandpass(rng.standard_normal(len(tt)), 4, 18) * np.exp(-tt * rng.uniform(55, 90)) * g * rng.uniform(0.5, 1)
        pan = rng.uniform(0.15, 0.85)
        add(clapL, c * (1 - pan) * 0.16, at + u); add(clapR, c * pan * 0.16, at + u)
fx = fx + 0.25 * reverb(fx, secs=1.0, seed=9) * (np.max(np.abs(fx)) + 1e-9)
claps = np.stack([clapL, clapR], axis=1)
if np.any(claps): claps = claps + 0.35 * np.stack([reverb(clapL, secs=1.2, seed=11), reverb(clapR, secs=1.2, seed=12)], axis=1) * np.max(np.abs(claps))
mixed = music + vo[:, None] + fx[:, None] * 0.9 + claps
mixed = np.tanh(mixed * 1.05) / np.tanh(1.05) * 0.94
sf.write(f"{d}/mix.wav", mixed, SR, subtype="PCM_16")
rms = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
sp = level > 0.02
if sp.any():
    print(f"mix ok {DUR}s | voice {rms(vo[sp]):.1f} dB | music under voice {rms(music[sp]):.1f} dB | in gaps {rms(music[~sp]):.1f} dB")
else:
    print(f"mix ok {DUR}s | silent voice (draft) | music {rms(music):.1f} dB")
