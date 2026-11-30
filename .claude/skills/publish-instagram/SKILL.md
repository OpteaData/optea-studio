---
name: publish-instagram
description: Publish finished reels to Instagram through the official Meta Graph API with optea-studio (`bin/studio publish`), or record a reel the user uploaded by hand. Use when the user says "publicá", "subí a Instagram", "post reel 2", "ya lo subí", or asks what has been published.
---

# Publish to Instagram

Publishing is outward-facing and cannot be undone from here (deleting a post is manual). Rules:

1. **Only on the user's explicit word, for named reels, in this conversation.** "Publicá el 2 y el 3" covers those
   two reels once. An earlier approval does not carry over to other reels or later sessions.
2. **Only final videos.** `out/<reel>.mp4`, never a `-draft.mp4`. If the user has not said they listened to it,
   ask — the agent cannot hear the audio.
3. **Caption checked.** `bin/studio caption <project> <reel>` passes, and the user has seen the text.

## Steps

1. If `private/CLAUDE.md` exists, read its publishing notes (account, caption style, what not to post).
2. `bin/studio publish <project> <reel>` — dry run: shows the video, size and caption. Show it to the user.
3. On the user's OK: `bin/studio publish <project> <reel> --yes`. It uploads, waits for processing, publishes,
   prints the permalink, copies the MP4 + caption to `STUDIO_PUBLISHED_DIR` and appends a row to `ledger.jsonl`.
4. Several reels: one at a time, and mind the quota (`bin/studio limit`).
5. On an error: do not retry blindly. Read the message (permissions, token expiry, format, quota), fix the cause,
   and tell the user. A container that was created but not published expires by itself after 24 hours.

## Uploaded by hand

If the user uploads a reel themselves: `bin/studio record <project> <reel> --url <permalink>` so the ledger stays
the single record of what went out.

## Setup

Missing `META_*` settings → walk the user through `docs/meta-setup.md`. Never ask them to paste a token in the chat:
they put it in `.env`.
