#!/usr/bin/env bash
# One-time setup after cloning (safe to re-run).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# 1. Commit guard: blocks private material from ever being committed.
git config core.hooksPath .githooks

# 2. Settings.
[ -f .env ] || { cp .env.example .env; echo "created .env from .env.example — fill in the keys"; }

# 3. Python (voice, pacing, mixing, Whisper check).
if [ ! -x .venv/bin/python ]; then
  if command -v uv >/dev/null; then uv venv -q --python 3.12 .venv; else python3 -m venv .venv; fi
fi
if command -v uv >/dev/null; then uv pip install -q --python .venv/bin/python -r requirements.txt
else .venv/bin/pip install -q -r requirements.txt; fi

# 4. Renderer (headless Chromium through Playwright).
[ -d node_modules/playwright ] || npm install --silent
npx --yes playwright install chromium >/dev/null

# 5. Private skills (if this checkout has a private/ folder): link them where the agent finds skills.
if [ -d private/skills ]; then
  for s in private/skills/*/; do
    name="$(basename "$s")"
    ln -sfn "../../private/skills/$name" ".claude/skills/$name"
    echo "linked private skill: $name"
  done
fi

bin/studio doctor || true
