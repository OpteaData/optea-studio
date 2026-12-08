"""Instagram metrics for the account's reels -> PUBLISHED/metrics.csv and metrics.json.

Reads every REELS item of the account (also the ones uploaded by hand), joins it with ledger.jsonl by media id or
permalink to get the reel name, and asks the Insights API for each one. Needs the `instagram_manage_insights`
permission on the token. Metric names change between API versions: a metric the API rejects is dropped and reported,
the rest are kept.
"""
import csv, json
from datetime import datetime, timezone

from studio import config
from studio.publish import _call, _settings

METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
           "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]
FALLBACK = {"likes": "like_count", "comments": "comments_count"}   # media fields, when insights lack them


def _media(base: str, user: str, token: str, limit: int = 200) -> list[dict]:
    out, url = [], f"{base}/{user}/media"
    params = {"fields": "id,caption,media_product_type,media_type,permalink,timestamp,like_count,comments_count", "limit": "50"}
    while url and len(out) < limit:
        page = _call("GET", url, params, token)
        out += page.get("data", [])
        url, params = page.get("paging", {}).get("next"), None
        if url:   # the next link already carries the query; drop the token from it, _call adds it back
            url = url.split("?")[0] + "?" + "&".join(p for p in url.split("?", 1)[1].split("&") if not p.startswith("access_token="))
    return out


def _insights(base: str, mid: str, token: str, metrics: list[str], rejected: set) -> dict:
    ms = [m for m in metrics if m not in rejected]
    try:
        res = _call("GET", f"{base}/{mid}/insights", {"metric": ",".join(ms)}, token)
    except SystemExit:
        vals = {}
        for m in ms:      # find the metric(s) this API version rejects, keep the others
            try:
                r = _call("GET", f"{base}/{mid}/insights", {"metric": m}, token)
                vals.update({x["name"]: x["values"][0]["value"] for x in r.get("data", []) if x.get("values")})
            except SystemExit:
                rejected.add(m)
        return vals
    return {x["name"]: x["values"][0]["value"] for x in res.get("data", []) if x.get("values")}


def fetch() -> list[dict]:
    user, token, base, _ = _settings()
    led = {}
    f = config.PUBLISHED / "ledger.jsonl"
    for line in (f.read_text().splitlines() if f.exists() else []):
        if line.strip():
            r = json.loads(line)
            for k in (r.get("media_id"), r.get("url")):
                if k:
                    led[str(k).rstrip("/")] = r["reel"]
    rejected, rows = set(), []
    for m in _media(base, user, token):
        if m.get("media_product_type") != "REELS":
            continue
        ins = _insights(base, m["id"], token, METRICS, rejected)
        reel = led.get(m["id"]) or led.get((m.get("permalink") or "").rstrip("/"))
        first = (m.get("caption") or "").strip().splitlines()[0][:90] if m.get("caption") else ""
        rows.append({"reel": reel or "", "published": (m.get("timestamp") or "")[:16], "permalink": m.get("permalink"),
                     "first_line": first, **{k: ins.get(k, m.get(FALLBACK.get(k, ""))) for k in METRICS}, "media_id": m["id"]})
    config.PUBLISHED.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (config.PUBLISHED / "metrics.json").write_text(json.dumps({"fetched_at": stamp, "rejected_metrics": sorted(rejected),
                                                               "reels": rows}, ensure_ascii=False, indent=1) + "\n")
    with open(config.PUBLISHED / "metrics.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["reel"])
        w.writeheader(); w.writerows(rows)
    if rejected:
        print("metrics this API version rejected (dropped):", ", ".join(sorted(rejected)))
    return rows


def show(rows: list[dict]) -> None:
    rows = sorted(rows, key=lambda r: -(r.get("views") or 0))
    print(f"{'views':>7} {'reach':>7} {'likes':>5} {'com':>4} {'shar':>4} {'save':>4} {'avg s':>6}  published         reel / first line")
    for r in rows:
        avg = r.get("ig_reels_avg_watch_time")
        avg = f"{avg / 1000:.1f}" if isinstance(avg, (int, float)) else "-"
        f = lambda k: r.get(k) if r.get(k) is not None else "-"  # noqa: E731
        print(f"{f('views'):>7} {f('reach'):>7} {f('likes'):>5} {f('comments'):>4} {f('shares'):>4} {f('saved'):>4} {avg:>6}  "
              f"{r['published']:16}  {r['reel'] or r['first_line']}")
    print(f"\n{len(rows)} reels -> {config.PUBLISHED / 'metrics.csv'}")


def accounts() -> list[dict]:
    """Facebook Login: the Instagram accounts the token can reach, through the Pages it manages."""
    token = config.env("META_ACCESS_TOKEN")
    if not token:
        raise SystemExit("set META_ACCESS_TOKEN in .env first (docs/meta-setup.md)")
    base = f"https://{config.env('META_GRAPH_HOST', 'graph.facebook.com')}/{config.env('META_GRAPH_VERSION', 'v25.0')}"
    res = _call("GET", f"{base}/me/accounts", {"fields": "name,instagram_business_account{id,username}"}, token)
    return [{"page": p.get("name"), "ig_user_id": (p.get("instagram_business_account") or {}).get("id"),
             "username": (p.get("instagram_business_account") or {}).get("username")} for p in res.get("data", [])]


def _norm_first(text: str) -> str:
    line = (text or "").strip().splitlines()[0] if (text or "").strip() else ""
    return " ".join(line.lower().split())[:72]


def sync() -> dict:
    """Reconcile Instagram Reels with ledger.jsonl and the local queue (backfills urls/ids, moves manual uploads)."""
    from studio import agenda
    user, token, base, _ = _settings()
    ig_reels = [m for m in _media(base, user, token) if m.get("media_product_type") == "REELS"]
    rows = agenda.ledger()
    items = agenda.load()

    # Build caption -> reel name map from PUBLISHED, SCHEDULED, READY, and default project's reels/
    cap_map: dict[str, str] = {}
    for folder in (config.PUBLISHED, config.SCHEDULED, config.READY):
        if folder.exists():
            for txt in folder.glob("*.txt"):
                key = _norm_first(txt.read_text(errors="replace"))
                if key:
                    cap_map.setdefault(key, agenda.strip_date(txt.stem))
    dp = config.default_project()
    if dp and (dp / "reels").is_dir():
        for d in (dp / "reels").iterdir():
            cap = d / "caption.txt"
            if d.is_dir() and cap.exists():
                key = _norm_first(cap.read_text(errors="replace"))
                if key:
                    cap_map.setdefault(key, d.name)

    by_id = {str(r["media_id"]): r for r in rows if r.get("media_id")}
    by_url = {str(r["url"]).rstrip("/"): r for r in rows if r.get("url")}
    by_reel = {r["reel"]: r for r in rows if r.get("reel")}

    updated, moved, unmatched = 0, 0, []
    for m in ig_reels:
        mid = str(m["id"])
        url = (m.get("permalink") or "").rstrip("/") or None
        ts = m.get("timestamp")
        key = _norm_first(m.get("caption") or "")
        row = by_id.get(mid) or (by_url.get(url) if url else None)
        reel = row["reel"] if row else cap_map.get(key)
        if not row and reel and reel in by_reel:
            row = by_reel[reel]
        if row:
            changed = False
            if not row.get("media_id"):
                row["media_id"] = mid; changed = True
            if url and not row.get("url"):
                row["url"] = url; changed = True
            if ts and not row.get("published_at"):
                row["published_at"] = ts; changed = True
            if changed:
                updated += 1
        elif reel:
            # Found a local reel (e.g. still in queue) that was uploaded manually
            for src in (config.SCHEDULED, config.READY):
                if agenda.find_media(src, reel, ".mp4"):
                    agenda._place(reel, src, config.PUBLISHED, prefix="")
                    break
            items = [x for x in items if x["reel"] != reel]
            new_row = {"reel": reel, "file": f"{reel}.mp4", "method": "manual", "media_id": mid,
                       "url": url, "published_at": ts}
            rows.append(new_row); by_reel[reel] = new_row; moved += 1
        else:
            unmatched.append((ts or "", key))

    agenda.save_ledger(rows)
    agenda.save(items)
    print(f"synced {len(ig_reels)} Instagram reels: {updated} ledger rows enriched, {moved} moved from queue to published")
    if unmatched:
        print(f"unmatched on Instagram ({len(unmatched)}):")
        for ts, key in unmatched[:10]:
            print(f"  {ts[:16]:16}  {key}")
    return {"total": len(ig_reels), "updated": updated, "moved": moved, "unmatched": len(unmatched)}
