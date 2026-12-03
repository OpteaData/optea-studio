# Reel format

A reel is a spoken script plus a web page that draws any instant of the video. The voice is generated first; its
timings become **cues**; the page places every animation relative to those cues; a headless browser screenshots the
page 30 times per second; the frames and a generated soundtrack become the MP4. Same inputs, same video.

## Project layout

```
<project>/
├── ESTADO.md          status: one row per reel (path, state, duration, music variant, caption), what to listen to
├── GUIONES.md         the findings and scripts of the batch, before they become files
├── datos/cifras.json  every figure the reels may use (the single source of numbers)
├── lib/<name>.js      literal subset of cifras.json for the pages: window.<NAME> = {...}  (generated, not hand-edited)
├── reels/<NN-slug>/
│   ├── script.json    the spoken script (below)
│   ├── reel.html      the page
│   ├── caption.txt    the post text for the platform
│   └── vo.json, vo.js, vo.wav, frames/, mix.wav …   (generated)
└── out/<NN-slug>.mp4  final video  (out/<NN-slug>-draft.mp4 when built from a draft voice)
```

`bin/studio new <name>` creates it under `STUDIO_PROJECTS_DIR`.

## script.json

```json
{
  "tempo": 1.1,
  "chunks": [
    ["La agenda cambió en una semana.", "hook", 0.35],
    ["El transporte pasó del quinto al primer lugar.", "first", 0.3],
    ["Lo medimos con Example. example data .com.", "cta"]
  ]
}
```

| Field | Meaning |
|---|---|
| `chunks` | `[text, cue, pause_after_s?]`. The text is sent to the voice as one take; `cue` names the moment the chunk starts (or `null`); the optional pause is inserted after the chunk without a new API call. |
| `tempo` | playback speed of the whole paced take, pitch kept. Default 1.1. |
| `voice` | voice id for this reel only; default `ELEVENLABS_VOICE_ID`. |
| `punch` | `true`: faster music bed with a kick on every beat, no fade-in. |
| `bpm` | overrides the music tempo. |
| `hits` | `[[cue, offset_s], …]`: an impact (with a short whoosh before it) at the cue time + offset. Use the same list in the page (`HITS`) so picture and sound land together. |
| `roll` | `[[cue, offset_s, length_s], …]`: a snare roll building up. |
| `applause` | `[[cue, offset_s, length_s], …]`: synthesized applause. |

## reel.html

The page is served by `studio/render.cjs` with the project as its root. `../../lib/<file>` is looked up in the
project's `lib/` first and then in the engine's `kit/` (logos under `../../lib/brand/` come from `STUDIO_BRAND_DIR`).
An optional faces library is served from `STUDIO_FACES_DIR` at `../../faces/`.

```html
<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>01 · Title</title>
<link rel="stylesheet" href="../../lib/kit.css">
<style>/* this reel's own styles */</style></head>
<body>
<div id="stage">
  <div class="scene" id="s1"> … </div>
  <div class="scene" id="end"></div>
</div>
<script src="../../lib/kit.js"></script>
<script src="../../lib/parts.js"></script>   <!-- optional illustrated blocks -->
<script src="../../lib/<name>.js"></script>  <!-- the project's figures -->
<script src="vo.js"></script>                <!-- voice timings: window.VO -->
<script>
const { $, ease, seg, rise, show } = K;
const cue = K.cues();               // {hook: 1.2, first: 4.8, …, _end} in video seconds
window.DUR = K.duration();          // voice + 1.9 s tail, rounded up to 0.5 s
console.assert(DATA.topics[0].name === "Transporte", "figures moved");   // assert every figure the reel says
const endR = K.endCard({ headline: "…", button: "…", url: "example.com" });
window.render = (t) => {            // deterministic: the same t always draws the same frame
  show($("s1"), 1 - seg(t, cue.cta - 0.3, 0.35));
  show($("end"), seg(t, cue.cta - 0.3, 0.35));
  rise($("title"), seg(t, 0.1, 0.5));
  endR(t - (cue.cta - 0.3));
};
K.loop();                           // real-time loop when opened in a browser (not while rendering)
</script></body></html>
```

Rules of the contract:

- `window.render(t)` must be a pure function of `t`: no `Date`, no `Math.random` (use `K.rnd(seed)` /
  `K.shuffle(arr, seed)`), no CSS transitions or animations, no state carried between calls.
- `window.DUR` must be set before the page finishes loading.
- Canvas: 1080 × 1920. Text inside y ≈ 270–1250.
- No console errors: the renderer prints them, and a failed `console.assert` means a figure moved.

## The kit (`K`)

| Helper | Use |
|---|---|
| `K.cues()`, `K.duration(tail)` | cue times from the voice; total duration |
| `K.seg(t, a, d)` | progress 0→1 of the window `[a, a+d]` |
| `K.ease`, `K.io`, `K.back`, `K.lerp`, `K.clamp` | easing and interpolation |
| `K.rise(el, p, dy)`, `K.pop(el, p)`, `K.show(el, o)`, `K.win(t, a, b)` | appear / pop / opacity with visibility / visible window with crossfades |
| `K.endCard({headline, button, url, size})` | the closing card; returns `render(u)` with `u` = seconds since it starts |
| `K.icon(name, size)` | line icons: clock, coin, home, shield, doc, play, search, up, down, check, user, mic, tv, tag, box, battery, bolt, ball, cal, chat, bars, link, alert, share |
| `K.rnd(seed)`, `K.shuffle(arr, seed)` | deterministic randomness |
| `K.screen`, `K.player`, `K.playerSet`, `K.person`, `K.mmss`, `K.ilus`, `K.hsl` (`parts.js`) | illustrated TV/stream screens, a video player card, faceless people, the «Ejemplo ilustrativo» tag |
| `K.impacts(cue, hits)`, `K.applyImpacts(fx, t, scene, flash)` | camera shake + flash on the same `hits` as script.json (the music puts the hit sound there) |
| `K.beats(el, t, [[time, html], …])` | one title per beat, popped in on each change |
| `K.blinkAt(t, seed)`, `K.talkAt(t, on, seed)`, `K.breathe(t, seed)` | life for illustrated characters (eyelids, mouth for reactions, breathing) |
| `K.runner(headSvg, phase, {bib, outfit, run, scale})` | a running figure carrying a head from a faces library (races) |
| `K.tvSet(x, y, w, h, on, headSvg, t, label, k)` | a TV set that warms up from static to a face (channels, programs) |
| `K.countUp(a, b, p, digits)` | a number counting up, decimal comma |
| `K.character({style, hair, skin, outfit, tie, glasses, tired, mood, mouth, blink, look})` | an invented cartoon person (nobody's likeness) for ads and examples; same frame as a faces-library bust |

Faces library: when `STUDIO_FACES_DIR` holds a `caras.js`/`faces.js`, a page loads it from `../../faces/<file>` and
passes `head(id, o)` / `bust(id, o)` SVG to the helpers above (`o = {mood, mouth, look, blink}`). The engine ships
no likeness of anyone.
| CSS (`kit.css`) | tokens `--ink --blue --green …`, classes `.scene .eyebrow .h .mono .sub .pill .chip .card .dark-card .tag-ilus`, fonts Montserrat (display) and Geist (text) |

## Commands

```
bin/studio tts     <project> <reel> --draft   # silent take with estimated timings: lay out the page for free
bin/studio stills  <project> <reel> 0.5,3,7   # contact sheet at those seconds -> reels/<reel>/sheet.jpg
bin/studio serve   <project>                  # open the pages in a browser, looping in real time
bin/studio tts     <project> <reel>           # the real take (spends quota)
bin/studio check   <project> <reel>           # Whisper transcript, low-confidence words, closing words
bin/studio pace    <project> <reel>           # after editing pauses/tempo in script.json (no API call)
bin/studio build   <project> <reel> [0-4]     # frames + soundtrack (music variant) -> out/<reel>.mp4
bin/studio caption <project> <reel>           # validate caption.txt
```
