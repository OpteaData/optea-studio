---
name: reels
description: Turn data into finished vertical reels (1080×1920 MP4 with cloned voice, generated music and an Instagram caption) with optea-studio — from a week of data, a report, or a figures file, through scripts, voice, deterministic pages and the final build. Use when the user asks for videos/reels/clips "from this week's data", "from this report", "make N videos". If the private workspace has a pipeline skill (e.g. `contenido`), that skill drives the whole run and uses this one for the reels. Scheduling/publishing: publish-instagram skill.
---

# Reels from data

You turn figures into short vertical videos. The engine is deterministic: you write a script and a page, the engine
does voice, timing, frames, music and encoding. Your judgment goes into **which findings are worth a reel** and
**how each one is told**.

## 0. Before anything

- If `private/CLAUDE.md` exists, read it first: it says where this workspace's data comes from, its brand voice,
  editorial rules, the faces library and how captions are written. Its rules override the defaults here.
- Read `docs/craft.md` (what makes a reel good) and `docs/reel-format.md` (files, script.json, page contract, kit).
- `bin/studio doctor` must pass for the parts you need (voice key only for real takes).

## 1. Inputs — ask only for what is missing

| Input | Default |
|---|---|
| Source | a figures file, a report folder, or "the data of week X" (the private workspace says how to pull it) |
| How many reels | "as many as the data supports": usually 1–4. Never stretch a weak finding to reach a number — say how many it supports and why. |
| Voice | `ELEVENLABS_VOICE_ID`; another only if the user names it for this batch |
| Style | **rich by default**: one metaphor world, illustrated characters, a hook, impacts (see §4a). "Sober" charts only if the user asks for them |

## 2. Project and figures

1. `bin/studio new <YYYY-MM-DD-slug>`.
2. Put every figure the batch may use in `datos/cifras.json`, computed by a script kept in `datos/` (so it can be
   re-run and audited) from the source data. Record in `ESTADO.md` where the data came from and when.
3. Generate `lib/<slug>.js` as a literal subset of `cifras.json` (`window.<NAME> = {...}`), never typed by hand.

## 3. Findings and scripts (GUIONES.md)

For each candidate finding write: the claim, the figure(s) and their path in `cifras.json`, why it is interesting.
Keep only findings that are true, specific and a little surprising; one finding per reel. Then for each reel:
the spoken chunks (hook first, ≤ ~12 chunks, ~30 s at tempo 1.1), the visual world (one world, elements that
transform), the end card line, and the caption draft. If the user asked to approve scripts, stop here and show them.

## 4a. The quality bar (every reel)

Plain bars or tables on a gradient read as a slide, not a reel: viewers scroll past. Every reel has:

1. **A hook in the first 1.5 s** — show the payoff first (the end state), then rewind and tell how it got there.
   First spoken line ≤ 6 words; a twist in the second ("And it wasn't X. It was Y.").
2. **One visual world that carries the data** — a race for rankings, a stock board for shares, TV screens for
   channels, a stage for who leads, scales for tone. Data marks live inside the world (runners' distance = rate).
3. **Characters** — if the reel is about people and a faces library exists (`/faces/…`), use it: labelled by name,
   blinking (`K.blinkAt`), breathing (`K.breathe`), mood following the beats; never speech bubbles or invented words.
   No library: abstract figures (`K.person`) or objects.
4. **Rhythm** — a title per beat (`K.beats`), `"punch": true` and 3–4 `"hits"` in script.json with the same list in
   the page (`K.impacts`), numbers that count (`K.countUp`), something moving in every frame.
5. **Honesty** — `console.assert` every figure against the data, a source line, rates when volumes differ.
6. **Clean craft** — never use emoji glyphs inside `reel.html` (Linux headless renders tofu/monochrome outlines; use
   `K.icon` or SVG shapes). When showing real app/site captures in phones, keep callout tags sparse (2–3 max) and clean
   so the frame never feels visually crowded.
7. **Close** — a two-option question to the audience, then the end card. On paid ads, keep a slim domain pill near
   `y ≈ 1200` with a downward arrow (`↓`) pointing to the platform's clickable link bar below, and write an ad-copy
   file (e.g. `anuncio.txt` with upload steps + UTM URL) instead of `caption.txt` so `studio build` never queues a paid
   ad into the organic `STUDIO_READY_DIR`.

If the workspace lists reference reels (private/CLAUDE.md), copy the closest one and adapt it: faster and keeps the
level. Look at the stills like a viewer: a frame with nothing moving or a face cut by the edge is a bug.

## 4. Each reel (one at a time)

1. `reels/<NN-slug>/script.json` (chunks with cues and short pauses).
2. `bin/studio tts <project> <reel> --draft` — silent take with estimated timings, free.
3. Write `reel.html` against the cues. Assert every figure it shows or says (`console.assert`).
4. `bin/studio stills <project> <reel> <times>` at the cue times; read `sheet.jpg`; fix layout, overlaps, safe zone,
   text size. Repeat until every scene reads with the sound off.
5. `bin/studio tts <project> <reel>` — the real take (spends quota; do it once the text is final).
   `bin/studio check <project> <reel>`: compare the transcript with the script; look at low-confidence words and the
   closing words. A real problem → change the text and take again; otherwise note the word for the user's ear.
6. Stills again at the new cue times (real timings differ from the draft).
7. `bin/studio build <project> <reel> <variant>` — a different music variant (0–4) per reel of the batch. Never two
   builds in parallel. Check the reported loudness (~ −14 LUFS) and look at 4–6 stills of the final.
8. `caption.txt` (per the private workspace's caption style if any; otherwise: hook line with the finding, the figure
   and its source, the call to action, 3–8 hashtags), then `bin/studio caption <project> <reel>`.
   With a final MP4 and a valid caption the reel is copied to the "ready" folder (`STUDIO_READY_DIR`) by itself.
9. Update the reel's row in `ESTADO.md` (path, state, duration, variant, caption) and the next reel to do.
   With `STUDIO_PROJECT` set, every command takes just `<reel>` (e.g. `bin/studio build 25 3`).

## 5. Hand over

List for each reel: the MP4 path, duration, the finding and its figures, the caption, anything illustrative rather
than real, and **the words to check by ear** (names, the closing line) — you cannot hear the audio or watch the
motion, so say so. Scheduling and publishing are the `publish-instagram` skill.
