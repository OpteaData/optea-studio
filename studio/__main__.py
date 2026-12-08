"""optea-studio command line.   bin/studio <command> …   (bin/studio help)

  doctor                                  check tools, settings and the commit guard
  new <name>                              create a project under STUDIO_PROJECTS_DIR
  data <project> <VAR> [name]             datos/<name>/cifras.json (or datos/cifras.json) -> lib/<name>.js (window.<VAR>)
  tts <project> <reel> [--draft] [stab]   voice-over take (spends ElevenLabs quota unless --draft)
  pace <project> <reel>                   re-apply pauses/tempo from script.json (no API call)
  check <project> <reel>                  Whisper transcript of the take, low-confidence words, closing words
  stills <project> <reel> <s,s,…>         stills at those seconds + contact sheet (reels/<reel>/sheet.jpg)
  build <project> <reel> [variant]        frames -> soundtrack -> MP4 (cleans frames/mix.wav; --keep-frames to keep)
  serve <project> [port]                  preview pages in a browser (loops in real time)
  caption <project> <reel>                validate reels/<reel>/caption.txt; with a final MP4 the reel enters the queue
  publish <project> <reel> [--yes]        publish to Instagram now (dry run without --yes)
  record <project> <reel> [--url URL]     log a reel uploaded by hand (move to STUDIO_PUBLISHED_DIR + ledger.jsonl)

  status                                  unified view: queue, paused, published, disk residuals
  agenda                                  alias of status
  schedule [reel …] [--from YYYY-MM-DD]   give ready videos the next free slots (STUDIO_WINDOW, STUDIO_PER_DAY)
  hold <reel>                             pause a scheduled video (alias: unschedule)
  unschedule <reel>                       back to ready/paused
  move <reel> <YYYY-MM-DD> [HH:MM]        change one slot
  drop <reel> [--reason TEXT]             discard a video from the queue (will not be published)
  due [--dry]                             publish what is due now (the timer runs this; scripts/install-timer.sh)
  sync                                    reconcile Instagram reels with ledger.jsonl and the local queue
  clean [--all] [--dry]                   remove residual frames/, mix.wav, temp wavs, drafts and duplicate out/*.mp4
  metrics                                 Instagram insights of the account's reels -> metrics.csv
  meta-accounts                           the Instagram account ids a Facebook-Login token can reach
  limit                                   Instagram API publishing quota used in the last 24 h

<project> is a path or a project name under STUDIO_PROJECTS_DIR (or examples/); with STUDIO_PROJECT set it can be
left out. <reel> may be a unique prefix.
"""
import json, os, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

from studio import config
from studio.config import ROOT, env

HERE = Path(__file__).resolve().parent
PY = sys.executable


def run(cmd: list, **kw):
    r = subprocess.run([str(c) for c in cmd], **kw)
    if r.returncode:
        raise SystemExit(r.returncode)
    return r


def node_env():
    e = dict(os.environ)
    e["STUDIO_BRAND_DIR"], e["STUDIO_FACES_DIR"] = str(config.BRAND), str(config.FACES)
    return e


def project_reel(args):
    """(project, reel dir, remaining args) from `<project> <reel> …`, or `<reel> …` with STUDIO_PROJECT set."""
    if len(args) >= 2 and config.find_project(args[0]):
        p = config.find_project(args[0])
        return p, config.reel_dir(p, args[1]), args[2:]
    dp = config.default_project()
    if dp and args:
        return dp, config.reel_dir(dp, args[0]), args[1:]
    raise SystemExit("needs <project> <reel> (or just <reel> when STUDIO_PROJECT is set)")


def project_and_rest(args):
    dp = config.default_project()
    if dp:
        return dp, args
    raise SystemExit("needs <project> (or STUDIO_PROJECT set)")


def cmd_new(args):
    if not args:
        raise SystemExit("needs a project name, e.g. 2026-12-01-weekly")
    p = config.PROJECTS / args[0]
    if p.exists():
        raise SystemExit(f"{p} already exists")
    for sub in ("reels", "out", "datos", "lib"):
        (p / sub).mkdir(parents=True)
    tpl = (ROOT / "docs" / "templates")
    for name in ("ESTADO.md", "GUIONES.md"):
        shutil.copy(tpl / name, p / name)
    print(f"created {p}\nnext: put the figures in datos/cifras.json, write GUIONES.md, then one folder per reel in reels/")


def cmd_data(args):
    if len(args) >= 2 and config.find_project(args[0]):
        p, rest = config.find_project(args[0]), args[1:]
    else:
        p, rest = project_and_rest(args)
    if not rest:
        raise SystemExit("needs [project] <VAR> [name]: writes lib/<name>.js from datos/<name>/cifras.json or datos/cifras.json")
    var, name = rest[0], (rest[1] if len(rest) > 1 else p.name)
    src = p / "datos" / name / "cifras.json"
    if not src.exists():
        src = p / "datos" / "cifras.json"
    data = json.loads(src.read_text())
    (p / "lib").mkdir(exist_ok=True)
    out = p / "lib" / f"{name}.js"
    out.write_text(f"// Generated by `studio data` from datos/cifras.json. Do not edit by hand: change the figures and re-run.\n"
                   f"window.{var} = {json.dumps(data, ensure_ascii=False)};\n")
    print(f"wrote {out} (window.{var}) from {src.relative_to(p)}")


def cmd_tts(args):
    p, d, rest = project_reel(args)
    run([PY, HERE / "tts.py", d, *rest])


def cmd_pace(args):
    p, d, rest = project_reel(args)
    run([PY, HERE / "pace.py", d])


def cmd_check(args):
    p, d, rest = project_reel(args)
    run([PY, HERE / "check.py", d])


def cmd_stills(args):
    p, d, rest = project_reel(args)
    if not rest:
        raise SystemExit("needs a comma list of seconds, e.g. 0.5,3,8,14")
    run(["node", HERE / "render.cjs", "stills", p, d.name, rest[0]], env=node_env())


def cmd_serve(args):
    p = config.find_project(args[0]) if args else None
    p = p or config.default_project() or config.project_dir(".")
    try:
        subprocess.run(["node", HERE / "render.cjs", "serve", p, *(args[1:2])], env=node_env())
    except KeyboardInterrupt:
        pass


def cmd_build(args):
    keep_frames = "--keep-frames" in args
    p, d, rest = project_reel([a for a in args if a != "--keep-frames"])
    variant = rest[0] if rest else "0"
    vo = json.loads((d / "vo.json").read_text()) if (d / "vo.json").exists() else None
    if vo is None:
        raise SystemExit(f"no vo.json in {d}: run `studio tts` (or `studio tts … --draft`) first")
    run(["node", HERE / "render.cjs", "frames", p, d.name], env=node_env())
    dur = (d / "dur.txt").read_text().strip()
    run([PY, HERE / "mix.py", d, dur, variant])
    (p / "out").mkdir(exist_ok=True)
    out = p / "out" / (d.name + ("-draft" if vo.get("draft") else "") + ".mp4")
    run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", d / "frames" / "f%05d.jpg", "-i", d / "mix.wav",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "slow", "-profile:v", "high",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out])
    run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "default=nw=1", out])
    loud = subprocess.run(["ffmpeg", "-hide_banner", "-i", out, "-af", "ebur128", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    lines = [ln.strip() for ln in loud.splitlines() if ln.strip().startswith("I:")]
    print("integrated loudness", lines[-1] if lines else "?")
    if not keep_frames:
        shutil.rmtree(d / "frames", ignore_errors=True)
        (d / "mix.wav").unlink(missing_ok=True)
    if vo.get("draft"):
        print("NOTE: draft voice (silent, estimated timings). Run `studio tts` for the real take before delivering.")
        print("->", out)
    else:
        r = _ready(p, d)
        if not r:
            print("->", out)


def _ready(p: Path, d: Path):
    from studio import agenda
    r = agenda.mark_ready(p, d, move=True)
    if r:
        print(f"queue -> {r}")
    return r


def _caption(d: Path) -> str:
    f = d / "caption.txt"
    if not f.exists():
        raise SystemExit(f"no caption: write {f}")
    return f.read_text().strip()


def cmd_caption(args):
    from studio.publish import caption_problems
    p, d, rest = project_reel(args)
    text = _caption(d)
    probs = caption_problems(text)
    tags = [w for w in text.split() if w.startswith("#")]
    print(f"{len(text)} characters, {len(tags)} hashtags")
    print("OK" if not probs else "PROBLEMS: " + "; ".join(probs))
    if probs:
        raise SystemExit(1)
    _ready(p, d)


def _out_mp4(p: Path, d: Path) -> Path:
    from studio import agenda
    for cand in (p / "out" / f"{d.name}.mp4",
                 agenda.find_media(config.SCHEDULED, d.name, ".mp4"),
                 agenda.find_media(config.READY, d.name, ".mp4")):
        if cand and cand.exists():
            return cand
    raise SystemExit(f"no final MP4 for {d.name} in {p / 'out'} or queue (a -draft.mp4 is never published)")


def _ledger(row: dict):
    config.PUBLISHED.mkdir(parents=True, exist_ok=True)
    with open(config.PUBLISHED / "ledger.jsonl", "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _copy_published(p: Path, d: Path, mp4: Path, caption: str):
    config.PUBLISHED.mkdir(parents=True, exist_ok=True)
    dst = config.PUBLISHED / f"{d.name}.mp4"
    if mp4.resolve() != dst.resolve():
        shutil.copy(mp4, dst)
    (config.PUBLISHED / f"{d.name}.txt").write_text(caption + "\n")


def cmd_publish(args):
    from studio import publish
    yes = "--yes" in args
    p, d, _ = project_reel([a for a in args if not a.startswith("--")])
    mp4, caption = _out_mp4(p, d), _caption(d)
    probs = publish.caption_problems(caption)
    print(f"video   {mp4} ({mp4.stat().st_size / 1e6:.1f} MB)\ncaption {len(caption)} chars\n---\n{caption}\n---")
    if probs:
        raise SystemExit("caption: " + "; ".join(probs))
    if not yes:
        print("dry run: nothing was published. Re-run with --yes to publish to Instagram.")
        return
    res = publish.publish(mp4, caption)
    print("published:", res.get("permalink") or res["media_id"])
    _copy_published(p, d, mp4, caption)
    _ledger({"reel": d.name, "project": p.name, "file": mp4.name, "method": "api", "media_id": res["media_id"],
             "url": res.get("permalink"), "published_at": res.get("timestamp") or datetime.now(timezone.utc).isoformat()})
    _leave_queue(d.name)


def _leave_queue(reel: str):
    """A reel published outside the agenda leaves ready/scheduled."""
    from studio import agenda
    items = [x for x in agenda.load() if x["reel"] != reel]
    if len(items) != len(agenda.load()):
        agenda.save(items)
    for folder in (config.READY, config.SCHEDULED):
        for ext in (".mp4", ".txt"):
            f = agenda.find_media(folder, reel, ext)
            if f:
                f.unlink(missing_ok=True)


def cmd_record(args):
    url = args[args.index("--url") + 1] if "--url" in args else None
    rest = [a for i, a in enumerate(args) if a != "--url" and (i == 0 or args[i - 1] != "--url")]
    p, d, _ = project_reel(rest)
    mp4, caption = _out_mp4(p, d), _caption(d)
    _copy_published(p, d, mp4, caption)
    _ledger({"reel": d.name, "project": p.name, "file": mp4.name, "method": "manual", "url": url,
             "published_at": datetime.now(timezone.utc).isoformat()})
    _leave_queue(d.name)
    print(f"recorded {d.name} in {config.PUBLISHED / 'ledger.jsonl'}")


def cmd_limit(args):
    from studio import publish
    print(json.dumps(publish.limit(), indent=1))


def _residual_bytes(project: Path) -> int:
    total = 0
    rdir = project / "reels"
    if rdir.is_dir():
        for d in rdir.iterdir():
            if not d.is_dir():
                continue
            for sub in ("frames", "stills"):
                p = d / sub
                if p.is_dir():
                    total += sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
            for name in ("mix.wav", "_asr.wav", "_paced.wav"):
                f = d / name
                if f.is_file():
                    total += f.stat().st_size
    return total


def cmd_status(args):
    from studio import agenda
    agenda.show()
    dp = config.default_project()
    if dp:
        res_mb = _residual_bytes(dp) / 1e6
        if res_mb >= 5:
            print(f"\ndisk residuals in {dp.name}: {res_mb:.0f} MB (run `bin/studio clean` to free)")


def cmd_agenda(args):
    cmd_status(args)


def cmd_schedule(args):
    from datetime import date
    from studio import agenda
    start = date.fromisoformat(args[args.index("--from") + 1]) if "--from" in args else None
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--from")]
    agenda.schedule(names or None, start)
    agenda.show()


def cmd_hold(args):
    from studio import agenda
    if not args:
        raise SystemExit("needs <reel>")
    agenda.unschedule(args[0])


def cmd_unschedule(args):
    cmd_hold(args)


def cmd_drop(args):
    from studio import agenda
    reason = args[args.index("--reason") + 1] if "--reason" in args else ""
    rest = [a for i, a in enumerate(args) if a != "--reason" and (i == 0 or args[i - 1] != "--reason")]
    if not rest:
        raise SystemExit("needs <reel> [--reason TEXT]")
    agenda.drop(rest[0], reason)


def cmd_sync(args):
    from studio import metrics
    metrics.sync()


def _clean_project(project: Path, include_wavs: bool, dry: bool) -> int:
    from studio import agenda
    freed = 0
    pub_set = {r.get("reel") for r in agenda.ledger()}
    rdir = project / "reels"
    if rdir.is_dir():
        for d in sorted(rdir.iterdir()):
            if not d.is_dir():
                continue
            for sub in ("frames", "stills"):
                p = d / sub
                if p.is_dir():
                    freed += sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
                    if not dry:
                        shutil.rmtree(p, ignore_errors=True)
            files = ["mix.wav", "_asr.wav", "_paced.wav"]
            if include_wavs and (d.name in pub_set or project != config.default_project()):
                files += ["vo_raw.wav", "vo.wav"]
            for name in files:
                f = d / name
                if f.is_file():
                    freed += f.stat().st_size
                    if not dry:
                        f.unlink(missing_ok=True)
    odir = project / "out"
    if odir.is_dir():
        for mp4 in sorted(odir.glob("*.mp4")):
            is_draft = mp4.stem.endswith("-draft")
            in_queue_or_pub = (
                (config.PUBLISHED / mp4.name).exists()
                or bool(agenda.find_media(config.SCHEDULED, mp4.stem, ".mp4"))
                or bool(agenda.find_media(config.READY, mp4.stem, ".mp4"))
            )
            if is_draft or in_queue_or_pub:
                freed += mp4.stat().st_size
                if not dry:
                    mp4.unlink(missing_ok=True)
    return freed


def cmd_clean(args):
    all_flag, dry = "--all" in args, "--dry" in args
    projects = []
    if all_flag:
        for rdir in sorted(config.PROJECTS.rglob("reels")):
            if rdir.is_dir():
                projects.append(rdir.parent)
    else:
        dp = config.default_project()
        if dp:
            projects.append(dp)
    if not projects:
        raise SystemExit("no project found to clean")
    total = 0
    for proj in projects:
        freed = _clean_project(proj, include_wavs=all_flag, dry=dry)
        total += freed
        if freed:
            print(f"  {'would free' if dry else 'freed':10} {freed / 1e6:7.1f} MB  {proj.relative_to(ROOT) if proj.is_relative_to(ROOT) else proj}")
    print(f"total {'would free' if dry else 'freed'}: {total / 1e6:.1f} MB")


def cmd_move(args):
    from studio import agenda
    if len(args) < 2:
        raise SystemExit("needs <reel> <YYYY-MM-DD> [HH:MM]")
    hhmm = args[2] if len(args) > 2 else agenda.window()[0].strftime("%H:%M")
    agenda.reschedule(args[0], datetime.fromisoformat(f"{args[1]}T{hhmm}").replace(tzinfo=agenda.tz()))
    agenda.show()


def cmd_due(args):
    from studio import agenda
    if not ("--dry" in args) and not (env("META_IG_USER_ID") and env("META_ACCESS_TOKEN")):
        items = agenda.load()
        if items:
            print("META_* not set in .env: nothing can be published yet (docs/meta-setup.md)")
        if any(datetime.fromisoformat(x["slot"]) <= agenda.now() for x in items):
            agenda.due(dry=True)   # still moves missed slots forward
        return
    n = agenda.due(dry="--dry" in args)
    if n == 0:
        print("nothing due")


def cmd_metrics(args):
    from studio import metrics
    metrics.show(metrics.fetch())


def cmd_meta_accounts(args):
    from studio import metrics
    rows = metrics.accounts()
    for r in rows:
        print(f"page «{r['page']}»  instagram @{r['username']}  META_IG_USER_ID={r['ig_user_id']}")
    if not rows:
        print("the token reaches no Page: assign the Page and the Instagram account to the system user (docs/meta-setup.md)")


def cmd_doctor(args):
    ok = True
    def line(good, what, hint=""):
        nonlocal ok
        ok &= bool(good)
        print(("  ok   " if good else "  MISS ") + what + ("" if good else f"  -> {hint}"))
    for tool in ("ffmpeg", "ffprobe", "node"):
        line(shutil.which(tool), tool, "install it")
    try:
        import numpy, soundfile  # noqa: F401
        line(True, "python: numpy, soundfile")
    except ImportError:
        line(False, "python: numpy, soundfile", "scripts/setup.sh")
    try:
        import faster_whisper  # noqa: F401
        line(True, "python: faster-whisper (studio check)")
    except ImportError:
        line(False, "python: faster-whisper (studio check)", "scripts/setup.sh")
    pw = os.environ.get("PW") or (ROOT / "node_modules" / "playwright")
    line(Path(pw).exists(), f"playwright ({pw})", "npm install && npx playwright install chromium")
    line(env("ELEVENLABS_API_KEY"), "ELEVENLABS_API_KEY", "set it in .env (only needed for real takes)")
    line(env("ELEVENLABS_VOICE_ID"), "ELEVENLABS_VOICE_ID", "set it in .env")
    print(("  ok   " if env("META_ACCESS_TOKEN") else "  --   ") + "META_* (only needed to publish; docs/meta-setup.md)")
    print(f"  dirs projects={config.PROJECTS}  default project={config.DEFAULT_PROJECT or '-'}  faces={config.FACES} "
          f"({'present' if config.FACES.is_dir() else 'none'})  brand={config.BRAND}")
    print(f"  videos ready={config.READY}  scheduled={config.SCHEDULED}  published={config.PUBLISHED}")
    print(f"  window {config.WINDOW} {config.TZ}, {config.PER_DAY}/day")
    hooks = subprocess.run(["git", "-C", ROOT, "config", "core.hooksPath"], capture_output=True, text=True).stdout.strip()
    line(hooks == ".githooks", "commit guard (core.hooksPath=.githooks)", "scripts/setup.sh")
    private = ROOT / "private"
    if private.is_dir():
        print("  private/ present: read private/CLAUDE.md")
    sys.exit(0 if ok else 1)


COMMANDS = {k[4:].replace("_", "-"): v for k, v in globals().items() if k.startswith("cmd_")}

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("help", "-h", "--help") or a[0] not in COMMANDS:
        print(__doc__)
        sys.exit(0 if not a or a[0] in ("help", "-h", "--help") else 2)
    COMMANDS[a[0]](a[1:])
