"""Publish a finished reel to Instagram through the official Instagram Graph API (Content Publishing, Reels).

Flow: create a REELS container with resumable upload -> upload the MP4 from disk (no public URL needed) ->
wait until the container is FINISHED -> media_publish -> read the permalink.

Settings (.env):
  META_IG_USER_ID       the Instagram professional account id (not the username)
  META_ACCESS_TOKEN     a token with content-publishing permission for that account
  META_GRAPH_HOST       graph.facebook.com (Facebook Login, default) or graph.instagram.com (Instagram Login)
  META_GRAPH_VERSION    default v25.0
The token is never printed. Meta caps API publishing per account (50 posts per rolling 24 h at the time of writing);
`limit()` reads the current usage.
"""
import json, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

from studio.config import env

CAPTION_MAX, HASHTAGS_MAX, MENTIONS_MAX = 2200, 30, 20


def caption_problems(text: str) -> list[str]:
    problems = []
    if not text.strip():
        problems.append("caption is empty")
    if len(text) > CAPTION_MAX:
        problems.append(f"caption has {len(text)} characters (max {CAPTION_MAX})")
    tags = [w for w in text.split() if w.startswith("#")]
    if len(tags) > HASHTAGS_MAX:
        problems.append(f"{len(tags)} hashtags (max {HASHTAGS_MAX})")
    mentions = [w for w in text.split() if w.startswith("@")]
    if len(mentions) > MENTIONS_MAX:
        problems.append(f"{len(mentions)} mentions (max {MENTIONS_MAX})")
    return problems


def _settings():
    user, token = env("META_IG_USER_ID"), env("META_ACCESS_TOKEN")
    if not user or not token:
        raise SystemExit("META_IG_USER_ID and META_ACCESS_TOKEN must be set in .env (see docs/meta-setup.md)")
    host = env("META_GRAPH_HOST", "graph.facebook.com")
    version = env("META_GRAPH_VERSION", "v25.0")
    return user, token, f"https://{host}/{version}", version


def _call(method: str, url: str, params: dict | None = None, token: str | None = None, data: bytes | None = None,
          headers: dict | None = None) -> dict:
    params = dict(params or {})
    if token and data is None:
        params["access_token"] = token
    q = urllib.parse.urlencode(params)
    if method == "GET":
        req = urllib.request.Request(f"{url}?{q}" if q else url, method="GET")
    elif data is not None:
        req = urllib.request.Request(url, data=data, method="POST", headers=headers or {})
    else:
        req = urllib.request.Request(url, data=q.encode(), method="POST",
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")[:600]
        if token:
            body = body.replace(token, "<token>")
        raise SystemExit(f"Graph API {e.code} on {url.split('?')[0]}: {body}")


def limit() -> dict:
    user, token, base, _ = _settings()
    return _call("GET", f"{base}/{user}/content_publishing_limit", {"fields": "quota_usage,config"}, token)


def publish(video: Path, caption: str, share_to_feed: bool = True, thumb_offset_ms: int | None = None) -> dict:
    user, token, base, version = _settings()
    problems = caption_problems(caption)
    if problems:
        raise SystemExit("caption: " + "; ".join(problems))
    size = video.stat().st_size

    params = {"media_type": "REELS", "upload_type": "resumable", "caption": caption,
              "share_to_feed": "true" if share_to_feed else "false"}
    if thumb_offset_ms is not None:
        params["thumb_offset"] = str(thumb_offset_ms)
    container = _call("POST", f"{base}/{user}/media", params, token)
    cid = container["id"]
    upload_url = container.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{version}/{cid}"
    print(f"container {cid} created; uploading {size / 1e6:.1f} MB")

    res = _call("POST", upload_url, data=video.read_bytes(),
                headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)})
    if not res.get("success", True):
        raise SystemExit(f"upload failed: {res}")

    for _ in range(120):   # up to 10 minutes of server-side processing
        st = _call("GET", f"{base}/{cid}", {"fields": "status_code,status"}, token)
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise SystemExit(f"container {cid} {code}: {st.get('status')}")
        time.sleep(5)
    else:
        raise SystemExit(f"container {cid} still processing after 10 minutes; publish it later with its id")

    media = _call("POST", f"{base}/{user}/media_publish", {"creation_id": cid}, token)
    mid = media["id"]
    info = _call("GET", f"{base}/{mid}", {"fields": "permalink,timestamp"}, token)
    return {"media_id": mid, "permalink": info.get("permalink"), "timestamp": info.get("timestamp")}
