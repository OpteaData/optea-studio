# optea-studio — agent instructions

This repo turns data into finished vertical reels (voice, picture, music, caption) and can publish them to
Instagram. It is **public**. The working copy may also hold a **private workspace** that is never committed.

## First

- If `private/CLAUDE.md` exists, read it before any task. It is the owner's knowledge base: where the data comes
  from, brand voice, editorial and legal rules, private skills, what has been published. It overrides defaults here.
- Talk to the user in their language. Code, comments and public docs are in English.

## What to use

| The user wants… | Use |
|---|---|
| "make this week's videos" end to end (data → findings → reels → schedule), when a private pipeline skill exists | that skill (e.g. `contenido`) |
| videos / reels from data, a week, a report | skill `reels` |
| to schedule, publish, log what was published, or read the metrics | skill `publish-instagram` |
| anything a private skill covers (e.g. client reports) | the skill linked from `private/skills/` |

The CLI is `bin/studio` (`bin/studio help`). Formats: `docs/reel-format.md`. What makes a reel good:
`docs/craft.md`. Instagram setup: `docs/meta-setup.md`.

## Public / private boundary (non-negotiable)

- Never commit anything from `private/`, `.env`, `projects/` or `videos/`, and never copy private content into a
  tracked file: data, figures, scripts about real people or clients, faces, reports, account ids, voice ids, keys.
  `.gitignore` is deny-by-default (only listed paths are tracked) and `scripts/guard.py` runs as the pre-commit hook;
  never bypass it (`--no-verify`). If it blocks something, move the content to `private/` — do not weaken the guard.
- Engine code stays generic: no tenant, client, person or outlet names, no absolute paths of this machine.
- Secrets live only in `.env`. Never print them, log them, or ask the user to paste them in the chat.

## Working rules

- Publishing is outward-facing. Immediate publishing only on the user's explicit word for named reels; scheduling
  (the timer publishes later) when the user's workflow says so — always show the agenda (skill `publish-instagram`).
- Reels default to the rich style (hook, one metaphor world, characters, impacts): `reels` skill §4a.
- Each real voice take spends quota: use `--draft` while laying out; take again only when the text changed.
- One `studio build` at a time.
- You cannot hear audio or watch motion: review with `studio stills` contact sheets and `studio check`, and tell
  the user what to check by ear.
- Commit or push only when the user asks.
