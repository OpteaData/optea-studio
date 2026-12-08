"""The publishing queue: ready/scheduled -> published, and the runner that publishes what is due.

Instagram's API publishes immediately (it has no "publish at" parameter), so scheduling is ours: a slot per video in
`<STUDIO_SCHEDULED_DIR>/agenda.json`, and `studio due` — run every few minutes by a timer — publishes the video whose
slot has come. Rules:
  - STUDIO_PER_DAY videos a day, each at a pseudo-random minute inside STUDIO_WINDOW (STUDIO_TZ), slots >= 20 min apart.
  - A slot that was missed (the machine was off, the token was not set yet) is never published late outside the
    window: it moves to the next free day.
  - A failed publish is retried on the next tick inside the window, three times at most, then left for a human.
Files: READY and SCHEDULED may be the same unified queue folder (recommended). Scheduled files carry a `YYYY-MM-DD_`
date prefix so the queue sorts chronologically in any file manager; ready/held files have no prefix. On publish,
`<reel>.mp4` + `<reel>.txt` move to PUBLISHED/ and PUBLISHED/ledger.jsonl gets one row per publication.
"""
import fcntl, json, random, re, shutil, subprocess
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from studio import config

GAP_MIN, MAX_ATTEMPTS, GRACE_MIN = 20, 3, 15
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_")


def tz() -> ZoneInfo:
    return ZoneInfo(config.TZ)


def window() -> tuple[time, time]:
    a, b = config.WINDOW.split("-")
    return time.fromisoformat(a.strip()), time.fromisoformat(b.strip())


def now() -> datetime:
    return datetime.now(tz())


def strip_date(stem: str) -> str:
    return _DATE_RE.sub("", stem)


def slot_prefix(slot_iso: str) -> str:
    return datetime.fromisoformat(slot_iso).astimezone(tz()).date().isoformat() + "_"


def _agenda_file() -> Path:
    return config.SCHEDULED / "agenda.json"


def load() -> list[dict]:
    f = _agenda_file()
    return json.loads(f.read_text()) if f.exists() else []


def save(items: list[dict]) -> None:
    config.SCHEDULED.mkdir(parents=True, exist_ok=True)
    items.sort(key=lambda x: x["slot"])
    tmp = _agenda_file().with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=1) + "\n")
    tmp.replace(_agenda_file())


def ledger() -> list[dict]:
    f = config.PUBLISHED / "ledger.jsonl"
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else []


def save_ledger(rows: list[dict]) -> None:
    config.PUBLISHED.mkdir(parents=True, exist_ok=True)
    tmp = (config.PUBLISHED / "ledger.jsonl").with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    tmp.replace(config.PUBLISHED / "ledger.jsonl")


def discarded() -> list[dict]:
    f = config.PUBLISHED / "discarded.jsonl"
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else []


def log(msg: str) -> None:
    config.SCHEDULED.mkdir(parents=True, exist_ok=True)
    line = f"{now().isoformat(timespec='seconds')} {msg}"
    with open(config.SCHEDULED / "agenda.log", "a") as f:
        f.write(line + "\n")
    print(line)


def notify(title: str, body: str) -> None:
    """Desktop notification when available (the runner works unattended)."""
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", "optea-studio", title, body], check=False)


def find_media(folder: Path, reel: str, ext: str = ".mp4") -> Path | None:
    """Locate `<reel><ext>` or `YYYY-MM-DD_<reel><ext>` inside folder."""
    if not folder.exists():
        return None
    direct = folder / f"{reel}{ext}"
    if direct.exists():
        return direct
    for p in sorted(folder.glob(f"*_{reel}{ext}")):
        if strip_date(p.stem) == reel:
            return p
    return None


def _place(reel: str, src: Path, dst: Path, prefix: str = "") -> None:
    """Move `<reel>` (.mp4 and .txt) from src to dst with optional date prefix."""
    dst.mkdir(parents=True, exist_ok=True)
    for ext in (".mp4", ".txt"):
        found = find_media(src, reel, ext)
        if found:
            target = dst / f"{prefix}{reel}{ext}"
            if found.resolve() != target.resolve():
                shutil.move(str(found), str(target))


def ready_reels() -> list[str]:
    """Reels present in READY that are not scheduled and not published."""
    if not config.READY.exists():
        return []
    sched = {x["reel"] for x in load()}
    pub = {r.get("reel") for r in ledger()}
    names = []
    for p in sorted(config.READY.glob("*.mp4")):
        r = strip_date(p.stem)
        if r not in sched and r not in pub and r not in names:
            names.append(r)
    return names


def state(reel: str) -> str:
    if any(r.get("reel") == reel for r in ledger()) or (config.PUBLISHED / f"{reel}.mp4").exists():
        return "published"
    if any(x["reel"] == reel for x in load()):
        return "scheduled"
    if find_media(config.READY, reel, ".mp4"):
        return "ready"
    if any(r.get("reel") == reel for r in discarded()):
        return "discarded"
    return "none"


def mark_ready(project: Path, reel_dir: Path, move: bool = True) -> Path | None:
    """Place the final MP4 + caption in the queue, unless the reel is already published."""
    mp4, cap = project / "out" / f"{reel_dir.name}.mp4", reel_dir / "caption.txt"
    if not mp4.exists() or not cap.exists():
        return None
    st = state(reel_dir.name)
    if st == "published":
        return None
    if st == "scheduled":
        row = next(x for x in load() if x["reel"] == reel_dir.name)
        prefix = slot_prefix(row["slot"])
        config.SCHEDULED.mkdir(parents=True, exist_ok=True)
        # remove any old prefixed copy before replacing
        for ext in (".mp4", ".txt"):
            old = find_media(config.SCHEDULED, reel_dir.name, ext)
            if old and old.name != f"{prefix}{reel_dir.name}{ext}":
                old.unlink(missing_ok=True)
        dst = config.SCHEDULED / f"{prefix}{reel_dir.name}.mp4"
        (shutil.move if move else shutil.copy)(str(mp4), str(dst))
        (config.SCHEDULED / f"{prefix}{reel_dir.name}.txt").write_text(cap.read_text().strip() + "\n")
        return dst
    config.READY.mkdir(parents=True, exist_ok=True)
    dst = config.READY / mp4.name
    (shutil.move if move else shutil.copy)(str(mp4), str(dst))
    (config.READY / f"{reel_dir.name}.txt").write_text(cap.read_text().strip() + "\n")
    return dst


def _slot_for(day: date, taken: list[datetime], seed: str) -> datetime | None:
    a, b = window()
    start, end = datetime.combine(day, a, tz()), datetime.combine(day, b, tz())
    span = int((end - start).total_seconds() // 60)
    rng = random.Random(f"{seed}{day.isoformat()}")
    for _ in range(60):
        cand = start + timedelta(minutes=rng.randint(0, max(span - 5, 0)))
        if all(abs((cand - t).total_seconds()) >= GAP_MIN * 60 for t in taken):
            return cand
    return None


def _first_day() -> date:
    a, _ = window()
    n = now()
    return n.date() if n.time() < (datetime.combine(n.date(), a) - timedelta(minutes=15)).time() else n.date() + timedelta(days=1)


def _next_slot(items: list[dict], reel: str, start: date) -> datetime:
    day = start
    for _ in range(400):
        taken = [datetime.fromisoformat(x["slot"]) for x in items if datetime.fromisoformat(x["slot"]).date() == day]
        if len(taken) < config.PER_DAY:
            s = _slot_for(day, taken, reel)
            if s:
                return s
        day += timedelta(days=1)
    raise SystemExit("no free slot in the next 400 days")


def schedule(reels: list[str] | None = None, start: date | None = None) -> list[dict]:
    """Give every ready video (or the named ones, in that order) the next free slot."""
    ready = ready_reels()
    if reels:
        names = []
        for r in reels:
            m = [x for x in ready if x == r or x.startswith(r)]
            if len(m) != 1:
                raise SystemExit(f"'{r}' is not one ready video (ready: {ready or 'none'})")
            names.append(m[0])
    else:
        names = ready
    if not names:
        raise SystemExit(f"nothing ready in {config.READY}")
    items, out = load(), []
    first = max(start or _first_day(), _first_day())
    for r in names:
        if not find_media(config.READY, r, ".txt"):
            raise SystemExit(f"{r} has no caption in {config.READY}")
        slot = _next_slot(items, r, first)
        row = {"reel": r, "slot": slot.isoformat(), "scheduled_at": now().isoformat(timespec="seconds"), "attempts": 0}
        items.append(row); out.append(row)
        _place(r, config.READY, config.SCHEDULED, prefix=slot_prefix(row["slot"]))
    save(items)
    for row in out:
        log(f"scheduled {row['reel']} for {row['slot']}")
    return out


def unschedule(reel: str) -> None:
    items = load()
    m = [x for x in items if x["reel"] == reel or x["reel"].startswith(reel)]
    if len(m) != 1:
        raise SystemExit(f"'{reel}' is not one scheduled video")
    items.remove(m[0]); save(items)
    _place(m[0]["reel"], config.SCHEDULED, config.READY, prefix="")
    log(f"held/unscheduled {m[0]['reel']} (no slot)")


def reschedule(reel: str, when: datetime) -> None:
    items = load()
    m = [x for x in items if x["reel"] == reel or x["reel"].startswith(reel)]
    if len(m) != 1:
        raise SystemExit(f"'{reel}' is not one scheduled video")
    m[0]["slot"] = when.isoformat(); m[0]["attempts"] = 0; m[0].pop("last_error", None)
    _place(m[0]["reel"], config.SCHEDULED, config.SCHEDULED, prefix=slot_prefix(m[0]["slot"]))
    save(items)
    log(f"moved {m[0]['reel']} to {m[0]['slot']}")


def drop(reel: str, reason: str = "") -> str:
    """Discard a reel from the queue so it will not be published."""
    items = load()
    candidates = sorted({x["reel"] for x in items} | set(ready_reels()))
    m = [x for x in candidates if x == reel or x.startswith(reel)]
    name = m[0] if len(m) == 1 else reel
    items = [x for x in items if x["reel"] != name]
    save(items)
    for folder in (config.READY, config.SCHEDULED):
        for ext in (".mp4", ".txt"):
            f = find_media(folder, name, ext)
            if f:
                f.unlink(missing_ok=True)
    config.PUBLISHED.mkdir(parents=True, exist_ok=True)
    with open(config.PUBLISHED / "discarded.jsonl", "a") as fh:
        fh.write(json.dumps({"reel": name, "discarded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                             "reason": reason or None}, ensure_ascii=False) + "\n")
    log(f"discarded {name}" + (f" ({reason})" if reason else ""))
    return name


def due(dry: bool = False) -> int:
    """Publish what is due now. Run by the timer every few minutes; safe to run any time (it holds a lock)."""
    config.SCHEDULED.mkdir(parents=True, exist_ok=True)
    with open(config.SCHEDULED / ".lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("another run holds the lock"); return 0
        items, t, published, tried = load(), now(), 0, False
        a, b = window()
        for it in sorted(items, key=lambda x: x["slot"]):
            slot = datetime.fromisoformat(it["slot"])
            if slot > t:
                continue
            day_end = datetime.combine(slot.date(), b, tz()) + timedelta(minutes=GRACE_MIN)
            if t > day_end:          # missed: never late outside the window, move to the next free day
                others = [x for x in items if x is not it]
                it["slot"] = _next_slot(others, it["reel"], max(t.date() + timedelta(days=1), _first_day())).isoformat()
                it["attempts"] = 0
                _place(it["reel"], config.SCHEDULED, config.SCHEDULED, prefix=slot_prefix(it["slot"]))
                log(f"missed slot for {it['reel']}; moved to {it['slot']}")
                continue
            if it.get("attempts", 0) >= MAX_ATTEMPTS:
                continue
            if tried:                # one attempt per tick: never two videos in the same minute, no hammering on errors
                break
            tried = True
            mp4 = find_media(config.SCHEDULED, it["reel"], ".mp4")
            cap = find_media(config.SCHEDULED, it["reel"], ".txt")
            if not mp4 or not cap:
                it["attempts"] = MAX_ATTEMPTS; it["last_error"] = "missing mp4 or caption in queue"
                log(f"missing files for {it['reel']} in {config.SCHEDULED}")
                continue
            if dry:
                print(f"would publish {it['reel']} now ({mp4})"); published += 1; continue
            from studio import publish
            try:
                res = publish.publish(mp4, cap.read_text().strip())
            except SystemExit as e:  # publish() reports API problems as SystemExit with the token redacted
                it["attempts"] = it.get("attempts", 0) + 1; it["last_error"] = str(e)[:500]
                log(f"publish failed for {it['reel']} (attempt {it['attempts']}/{MAX_ATTEMPTS}): {it['last_error']}")
                if it["attempts"] >= MAX_ATTEMPTS:
                    notify("optea-studio: no se pudo publicar", f"{it['reel']}: {it['last_error'][:180]}")
                continue
            _place(it["reel"], config.SCHEDULED, config.PUBLISHED, prefix="")
            with open(config.PUBLISHED / "ledger.jsonl", "a") as f:
                f.write(json.dumps({"reel": it["reel"], "file": f"{it['reel']}.mp4", "method": "api", "media_id": res["media_id"],
                                    "url": res.get("permalink"), "slot": it["slot"],
                                    "published_at": res.get("timestamp") or datetime.now(timezone.utc).isoformat()},
                                   ensure_ascii=False) + "\n")
            items.remove(it); published += 1
            log(f"published {it['reel']}: {res.get('permalink') or res['media_id']}")
            notify("optea-studio: publicado", f"{it['reel']}\n{res.get('permalink') or ''}")
        save(items)
        return published


def show(limit_published: int = 8) -> None:
    a, b = window()
    meta_ok = bool(config.env("META_IG_USER_ID") and config.env("META_ACCESS_TOKEN"))
    print(f"window  {a.strftime('%H:%M')}–{b.strftime('%H:%M')} {config.TZ} · {config.PER_DAY}/day · Meta API: {'OK' if meta_ok else 'not configured'}")
    items = load()
    print(f"\nscheduled ({len(items)}) — {config.SCHEDULED}:" + ("" if items else " none"))
    for it in items:
        s = datetime.fromisoformat(it["slot"]).astimezone(tz())
        mp4 = find_media(config.SCHEDULED, it["reel"], ".mp4")
        miss = "  [MISSING MP4]" if not mp4 else ""
        extra = f"  ! {it['attempts']} failed: {it.get('last_error', '')[:80]}" if it.get("attempts") else ""
        print(f"  {s.strftime('%a %d/%m %H:%M')}  {it['reel']}{miss}{extra}")
    ready = ready_reels()
    if ready:
        print(f"\nready / paused ({len(ready)}) — {config.READY}:")
        for r in ready:
            print(f"  {r}")
    rows = ledger()
    print(f"\npublished ({len(rows)} total, last {min(limit_published, len(rows))}) — {config.PUBLISHED}:" + ("" if rows else " none"))
    for r in sorted(rows, key=lambda x: x.get("published_at") or "")[-limit_published:]:
        dt = (r.get("published_at") or "unknown")[:16]
        print(f"  {dt:16}  {r['reel']:34}  {r.get('method', ''):6}  {r.get('url') or ''}")
    disc = discarded()
    if disc:
        print(f"\ndiscarded ({len(disc)}): " + ", ".join(d["reel"] for d in disc[-10:]))
