# optea-studio

**From data to a published reel, driven by an agent.** optea-studio turns a figures file into finished vertical
videos — cloned voice-over, animated data scenes, an original music bed, a caption — and publishes them to
Instagram. An AI coding agent (Claude Code, Codex, OpenCode…) writes the script and the scenes; everything around
it is deterministic: same inputs, same video.

It is the engine behind the reels of [Optea](https://opteadata.com), a media-monitoring platform for Latin America,
open-sourced so others can use it with their own data.

```
datos/cifras.json ──► script.json ──► voice take ──► cues ──► reel.html ──► 30 fps frames ──► MP4 ──► Instagram
   (your figures)      (the agent)    (ElevenLabs)   (timing)  (the agent)   (headless Chrome)  (+music)  (Graph API)
```

## Why it looks like this

- **The model writes, the pipeline guarantees.** The LLM picks the findings and writes the script and the page.
  The voice timings drive every animation; the page is a pure function `render(t)`; the figures the video shows
  are asserted against the data file, so a number that drifts breaks the build instead of shipping.
- **Cheap to iterate.** `--draft` lays out a reel with a silent take and estimated timings: contact sheets cost
  nothing, and the paid voice take happens once, when the text is final.
- **No stock material.** Scenes and illustrations are drawn in code; the music is composed in code
  (`studio/mix.py`), so there is nothing to license.
- **Lessons, not taste.** [`docs/craft.md`](docs/craft.md) lists what made reels work, each rule learned from a
  review note: the picture tells the story with the sound off, one visual world per reel, 110 % pace, the closing
  line is where cloned voices stutter.

## Quick start

Requirements: Python 3.12+, Node 20+, ffmpeg.

```bash
git clone https://github.com/OpteaData/optea-studio && cd optea-studio
scripts/setup.sh                       # venv, Playwright + Chromium, commit guard, .env from .env.example

# the bundled example, no API keys needed (silent draft voice)
bin/studio tts   examples/demo 01 --draft
bin/studio stills examples/demo 01 1.2,4.5,8,11,15,18
bin/studio build examples/demo 01      # -> examples/demo/out/01-la-agenda-se-dio-vuelta-draft.mp4
```

With an ElevenLabs key and voice in `.env`, `bin/studio tts examples/demo 01` makes the real take and the next build
is the final video. To publish, set up the Meta app once ([`docs/meta-setup.md`](docs/meta-setup.md)). Instagram's
API has no "publish at", so optea-studio keeps its own agenda: `bin/studio schedule` gives each finished video a slot
(one a day inside a window you choose) and a systemd timer publishes it when the slot comes.

## With an agent

Open the repo in your agent and ask in plain words:

> Con los datos de `datos/cifras.json` de este proyecto, hacé los reels que den los datos.

> Make two reels from this week's figures and write the Instagram captions.

> Publish reel 02.

The agent follows [`CLAUDE.md`](CLAUDE.md) (also `AGENTS.md`) and two skills: `reels` (data → finished MP4s and
captions) and `publish-instagram` (explicit-OK publishing + ledger). Formats are in
[`docs/reel-format.md`](docs/reel-format.md).

## Bring your own private workspace

The engine knows nothing about whose data it renders. Your data, scripts, illustrations of real people, reports and
the record of what you published live in a `private/` folder next to the code (plus `.env` for keys):

- `.gitignore` is **deny-by-default**: only the engine's own paths are tracked; anything new stays out until listed.
- `scripts/guard.py` runs before every commit and blocks private paths, any value from `.env`, credential-shaped
  strings and a private list of names (`private/guard-terms.txt`). `python3 scripts/guard.py --all` audits the repo.
- `private/CLAUDE.md` is read by the agent first, so your editorial rules, data sources and caption style apply
  without living in the public repo. Private skills in `private/skills/` are linked in by `scripts/setup.sh`.

## Commands

```
bin/studio new <name>                    create a project
bin/studio data <project> <VAR>          datos/cifras.json -> lib/<project>.js for the pages
bin/studio tts <project> <reel> [--draft]
bin/studio check <project> <reel>        Whisper transcript: low-confidence words, closing words
bin/studio stills <project> <reel> <s,…> contact sheet
bin/studio serve <project>               live preview in a browser
bin/studio build <project> <reel> [0-4]  final MP4 (music variant 0–4)
bin/studio caption <project> <reel>      validate the caption; final MP4 + caption -> ready folder
bin/studio schedule [reel …]             one a day at a random minute inside STUDIO_WINDOW
bin/studio agenda | unschedule | move    see / change the agenda
bin/studio due                           publish what is due (a systemd timer runs it: scripts/install-timer.sh)
bin/studio publish | record | limit      publish now, log a manual upload, API quota
bin/studio metrics                       views, reach, watch time… of the account's reels -> metrics.csv
bin/studio doctor
```

## Credits

Inspired by [brag](https://github.com/latent-spaces/brag), the agent skill that makes launch videos of software
projects; optea-studio applies the same idea to data. Fonts: Montserrat and Geist (SIL OFL 1.1, `kit/fonts/`).

## License

MIT for the code. The Optea logos in `brand/` are trademarks of OpteaData: replace them with your own
(`STUDIO_BRAND_DIR`).
