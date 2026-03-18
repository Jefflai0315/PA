import json
import shutil
from pathlib import Path


IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
VID_EXTS = {".mp4", ".webm"}


def _load_config() -> dict:
    p = Path("config.json")
    if not p.exists():
        raise FileNotFoundError("config.json not found")
    return json.loads(p.read_text(encoding="utf-8"))


def _iter_files(folder: Path, exts: set[str]) -> list[Path]:
    if not folder.exists():
        return []
    return sorted([p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in exts])


def _copy_all(src_files: list[Path], dst_dir: Path) -> int:
    dst_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in src_files:
        shutil.copy2(p, dst_dir / p.name)
        n += 1
    return n


def publish_seedream(task: dict, repo_root: Path, assets_root: Path) -> None:
    # Section A expects before/after pairing by filename stem.
    input_dir = repo_root / task.get("input_dir", "inputs/seedream")
    output_dir = repo_root / task.get("output_dir", "generated/seedream")

    before_dir = assets_root / "A" / "before"
    after_dir = assets_root / "A" / "after"

    in_files = _iter_files(input_dir, IMG_EXTS)
    out_files = _iter_files(output_dir, IMG_EXTS)

    c1 = _copy_all(in_files, before_dir)
    c2 = _copy_all(out_files, after_dir)
    print(f"[publish:{task.get('name','seedream')}] copied {c1} before, {c2} after into assets/A/")


def publish_seedance(task: dict, repo_root: Path, assets_root: Path) -> None:
    # Section B discovers any videos in assets/B
    output_dir = repo_root / task.get("output_dir", "generated/seedance")
    b_dir = assets_root / "B"

    out_files = _iter_files(output_dir, VID_EXTS)
    c = _copy_all(out_files, b_dir)
    print(f"[publish:{task.get('name','seedance')}] copied {c} video(s) into assets/B/")


def publish_wan_v2v(task: dict, repo_root: Path, assets_root: Path) -> None:
    # Default to section D (assets/D) since wan is v2v and often "final/story-ish".
    section = (task.get("publish") or {}).get("section", "D")
    output_dir = repo_root / task.get("output_dir", "generated/wan")
    dst_dir = assets_root / str(section)

    out_files = _iter_files(output_dir, VID_EXTS)
    c = _copy_all(out_files, dst_dir)
    print(f"[publish:{task.get('name','wan_v2v')}] copied {c} video(s) into assets/{section}/")


def main() -> int:
    cfg = _load_config()
    tasks = cfg.get("tasks")
    if not isinstance(tasks, list):
        print("config.json has no tasks[]; nothing to publish")
        return 0

    repo_root = Path(".").resolve()
    assets_root = repo_root / "demo-board" / "assets"

    for task in tasks:
        if not isinstance(task, dict) or not task.get("enabled", True):
            continue
        pub = task.get("publish") or {}
        if not pub.get("enabled", False):
            continue

        t = task.get("type")
        if t == "seedream":
            publish_seedream(task, repo_root, assets_root)
        elif t == "seedance":
            publish_seedance(task, repo_root, assets_root)
        elif t == "wan_v2v":
            publish_wan_v2v(task, repo_root, assets_root)

    print("Done. Now run: python demo-board/scripts/build-manifest.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

