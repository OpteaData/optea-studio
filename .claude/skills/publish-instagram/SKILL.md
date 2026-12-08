---
name: publish-instagram
description: Schedule and publish finished reels to Instagram through the official Meta Graph API with optea-studio — the agenda (`bin/studio schedule`, one a day inside a time window, published by a timer), immediate publishing (`bin/studio publish`), recording a reel uploaded by hand, and reading the account's metrics. Use when the user says "programalos", "publicá", "subí a Instagram", "¿qué está programado?", "ya lo subí", "¿qué funcionó?".
---

# Schedule and publish to Instagram

Instagram's API publishes immediately; it has no "publish at" parameter. optea-studio keeps its own agenda and a
timer publishes each video when its slot comes. Folders: unified queue (`STUDIO_READY_DIR` / `STUDIO_SCHEDULED_DIR`,
with `YYYY-MM-DD_<reel>.mp4` for scheduled items, `agenda.json`, `agenda.log`) → published (`STUDIO_PUBLISHED_DIR`,
with `ledger.jsonl` and `discarded.jsonl`). With `STUDIO_PROJECT` set, commands take just `<reel>`.

## The agenda (the normal way)

1. Only final videos enter the queue: a build with the real voice and a valid caption (`bin/studio caption <reel>`).
2. `bin/studio schedule` — every ready video gets the next free day, `STUDIO_PER_DAY` a day, at a pseudo-random
   minute inside `STUDIO_WINDOW` (`STUDIO_TZ`). Named reels: `bin/studio schedule 25 26`; from a date: `--from`.
   Scheduling is publishing on a timer: do it when the user's workflow says so (a pipeline skill that schedules by
   design, or the user's word), and always show `bin/studio status` afterwards.
3. Change it: `bin/studio hold <reel>` (pause, back to ready without a slot), `bin/studio move <reel> <YYYY-MM-DD> [HH:MM]`,
   `bin/studio drop <reel> [--reason ...]` (discard so it will not be published).
4. The timer (`scripts/install-timer.sh`, a systemd user timer) runs `bin/studio due` every 5 minutes in the window:
   one publish attempt per run, three attempts per video, a desktop notification on success or final failure.
   A slot missed because the machine was off or the token was not set moves to the next free day — never late.
   Check it: `systemctl --user list-timers optea-studio-due.timer`, `bin/studio status`, `agenda.log`.
5. Reconcile manual uploads: `bin/studio sync` matches Instagram Reels against `ledger.jsonl` and the queue.

## Publish one now

Outward-facing and not undoable from here: only on the user's explicit word for named reels.
`bin/studio publish <reel>` (dry run: video, size, caption) → on the OK `bin/studio publish <reel> --yes`.
It leaves the agenda if it was scheduled.

## Uploaded by hand

`bin/studio record <reel> --url <permalink>` so the ledger stays the single record of what went out.

## Metrics

`bin/studio metrics` reads every reel of the account (also the ones uploaded by hand) with its insights (views,
reach, likes, comments, shares, saves, average watch time) into `metrics.csv` / `metrics.json` next to the ledger.
Metric names change between API versions: rejected ones are listed and skipped.

## Errors and setup

Do not retry blindly: read the message (permissions, token, format, quota — `bin/studio limit`), fix the cause,
tell the user. Missing `META_*` → `docs/meta-setup.md`. Never ask for a token in the chat: it goes in `.env`.
