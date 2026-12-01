# What makes a good data reel

Lessons from the first batches of reels made with this engine (Nov 2026), each one learned from a review note.
Read before writing a script or a page. Brand-, client- and people-specific rules belong in your private
workspace (`private/CLAUDE.md`), not here.

## The picture tells the story

1. **Understood with the sound off.** Most people watch muted. No subtitles: the scenes carry the finding and
   on-screen text stays short — a date, a figure, a label.
2. **One visual world per reel.** Each scene grows out of the previous one and the same elements transform: a
   timeline becomes a ranking, a card flips into a chart. A string of unrelated scenes cut one after another was
   the most rejected structure.
3. **Variety across a batch, consistency within the brand.** Reels in one batch may live in very different worlds
   (a theatre, a race, a comic page) as long as the end card, the palette accents and the fonts stay the brand's.
   End cards sit on the plain dark background, never over a busy or high-contrast backdrop.
4. **Safe zone.** Keep text between y ≈ 270 and y ≈ 1250 of the 1920 px frame: the platform UI covers the rest.

## Pace

5. **Brisk.** Slow videos were the most repeated complaint. The take plays at 110 % of its natural speed
   (`"tempo": 1.1`, the default). Pauses between chunks are short (0.3–0.9 s). A 12-chunk script lands near 30 s.
6. Scenes are tied to the voice cues, so a change of voice or tempo re-times the picture. Fixed offsets inside a
   scene (`cue.x + 1.4`) do not scale: look at a contact sheet again after any speed change.

## Script

7. **Improve the text, do not read it out.** One finding per reel, told with its strongest figure first. The product
   is the subject ("X solves that"); the narrator never introduces themselves.
8. **Every reel ends with a spoken call to action and the domain**, and the same on the end card.
9. **Honest data.** Every figure said or shown comes from the project's `datos/cifras.json`, and the page asserts it
   (`console.assert`), so a figure that drifts breaks the render instead of shipping. A mock-up that is not real
   data carries an on-screen tag («Ejemplo ilustrativo», `K.ilus`). Real people are never shown saying words they
   did not say: no speech bubbles, quotes only verbatim and attributed.

## Writing for a cloned voice

10. **Spell things the way they should sound.** A domain is written as it is spoken (`example data .com`).
11. **Avoid words the voice distorts.** A short imperative like «Leé» came out as «Lí»; «Consultá» did not.
12. **One take per reel**, in one request, so the tone is even. Pauses and tempo are applied afterwards by
    `studio pace` without calling the API again — and every new take spends quota.
13. **The closing line is the fragile spot.** One take stuttered on the domain and the automatic transcript did not
    show it: Whisper normalises stutters, so a clean transcript is not proof. Always list the closing words and the
    proper names for a human to check by ear.

## Sound

14. **Music present but under the voice**: about −14 LUFS integrated for the whole mix. The bed is composed in code
    (`studio/mix.py`), so there is no third-party material to license. Use a different variant (0–4) for each reel
    of a batch so they do not all sound the same; `"punch"`, `"hits"`, `"roll"` and `"applause"` in `script.json`
    add energy where the story asks for it.

## Format and delivery

15. 1080 × 1920, 30 fps, H.264 + AAC MP4. A fix to a delivered video overwrites the same file name.
16. **The agent cannot hear audio or watch motion.** Review is by contact sheets (`studio stills`) and the Whisper
    transcript (`studio check`). Say so in every delivery and list what deserves a listen.
17. **One build at a time.** Three builds in parallel once left the mixer stuck for 30 minutes (numpy threads
    oversubscribed); alone it takes seconds. Frames survive a killed build: re-run `studio build`.

## What the audience rewarded

18. **Characters and a world beat charts.** The reels with illustrated people inside a metaphor (a race, a stage,
    a wall that blows up) were received far better than clean bar charts on a gradient; a batch made in the "sober"
    style was rejected as a step back. Default to the rich style; charts are a scene inside the world, not the reel.
19. **Payoff first.** Open on the end state (who is ahead now), then rewind to tell how it got there: the first
    frame already answers "why should I watch".
20. **Copy the best reel that fits, then adapt.** Starting from a blank page drifts back to the simplest layout.
