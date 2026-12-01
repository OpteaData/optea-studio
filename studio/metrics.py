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
