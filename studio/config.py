"""Settings and paths. Values come from the environment, then from `.env` at the repo root (never overriding a
variable that is already set). Nothing here prints a secret."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv(ROOT / ".env")


def env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name, "")
    return value if value else default


def path_setting(name: str, default: str) -> Path:
    p = Path(env(name, default)).expanduser()
    return p if p.is_absolute() else ROOT / p


PROJECTS = path_setting("STUDIO_PROJECTS_DIR", "projects")
DEFAULT_PROJECT = env("STUDIO_PROJECT")          # project used when a command gets only <reel>
FACES = path_setting("STUDIO_FACES_DIR", "faces")
BRAND = path_setting("STUDIO_BRAND_DIR", "brand")
# A finished video moves through three folders: ready (built + caption, not scheduled) -> scheduled -> published.
READY = path_setting("STUDIO_READY_DIR", "videos/ready")
SCHEDULED = path_setting("STUDIO_SCHEDULED_DIR", "videos/scheduled")
PUBLISHED = path_setting("STUDIO_PUBLISHED_DIR", "videos/published")
KIT = ROOT / "kit"
LANGUAGE = env("STUDIO_LANGUAGE", "es")
TZ = env("STUDIO_TZ", "UTC")                      # publishing window time zone, e.g. America/Argentina/Buenos_Aires
WINDOW = env("STUDIO_WINDOW", "19:30-21:00")     # daily publishing window, local to STUDIO_TZ
PER_DAY = int(env("STUDIO_PER_DAY", "1"))        # videos per day


def find_project(name_or_path: str) -> Path | None:
    p = Path(name_or_path).expanduser()
    for cand in (p, Path.cwd() / p, PROJECTS / name_or_path, ROOT / "examples" / name_or_path):
        if (cand / "reels").is_dir():
            return cand.resolve()
    return None


def project_dir(name_or_path: str) -> Path:
    """A project is a folder with reels/<name>/. Accepts a path, or a name under STUDIO_PROJECTS_DIR."""
    p = find_project(name_or_path)
    if p is None:
        raise SystemExit(f"no project with a reels/ folder at '{name_or_path}' (looked in ., {PROJECTS}, examples/)")
    return p


def default_project() -> Path | None:
    return find_project(DEFAULT_PROJECT) if DEFAULT_PROJECT else None


def reel_dir(project: Path, reel: str) -> Path:
    d = project / "reels" / reel
    if not d.is_dir():
        matches = sorted(x.name for x in (project / "reels").iterdir() if x.is_dir() and x.name.startswith(reel))
        if len(matches) == 1:
            return project / "reels" / matches[0]
        raise SystemExit(f"reel '{reel}' not found in {project}/reels (matches: {matches or 'none'})")
    return d
