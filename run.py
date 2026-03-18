import json
import shutil
from pathlib import Path

from wavespeed_client import (
    WaveSpeedClient,
    WaveSpeedError,
    download_to,
    image_file_to_data_uri,
)


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def _load_config(path: str | Path) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"Config file not found: {p}. Copy config.example.json -> config.json and edit it."
        )
    return json.loads(p.read_text(encoding="utf-8"))


def _iter_images(input_dir: str | Path) -> list[Path]:
    d = Path(input_dir)
    if not d.exists():
        return []
    files = [p for p in d.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
    return sorted(files)


def _safe_stem(p: Path) -> str:
    # keep filenames predictable
    return p.stem.replace(" ", "_")


def run_seedream(client: WaveSpeedClient, cfg: dict, common: dict) -> None:
    if not cfg.get("enabled", True):
        return

    input_dir = cfg.get("input_dir", "inputs/seedream")
    output_dir = Path(cfg.get("output_dir", "generated/seedream"))
    output_dir.mkdir(parents=True, exist_ok=True)

    prompt = cfg["prompt"]
    size = cfg.get("size")
    timeout_s = int(cfg.get("timeout_s", 600))
    async_mode = bool(common.get("async_mode", False))

    max_side = int(common.get("max_side", 1024))
    quality = int(common.get("quality", 82))

    images = _iter_images(input_dir)
    if not images:
        print(f"[seedream] no images found in {input_dir}")
        return

    print(f"[seedream] processing {len(images)} image(s) from {input_dir}")
    for img_path in images:
        data_uri = image_file_to_data_uri(img_path, max_side=max_side, quality=quality)
        res = client.seedream_edit(
            images=[data_uri],
            prompt=prompt,
            size=size,
            enable_sync_mode=not async_mode,
            timeout_s=timeout_s,
        )
        out_url = res.outputs[0]
        out_path = output_dir / f"{_safe_stem(img_path)}.png"
        download_to(out_url, out_path)
        print(f"[seedream] saved {out_path}")


def run_seedance(client: WaveSpeedClient, cfg: dict, common: dict) -> None:
    if not cfg.get("enabled", False):
        return

    input_dir = cfg.get("input_dir", "inputs/seedance")
    output_dir = Path(cfg.get("output_dir", "generated/seedance"))
    output_dir.mkdir(parents=True, exist_ok=True)

    prompt = cfg["prompt"]
    timeout_s = int(cfg.get("timeout_s", 900))
    duration = int(cfg.get("duration", 5))
    camera_fixed = bool(cfg.get("camera_fixed", False))
    seed = int(cfg.get("seed", -1))
    async_mode = bool(common.get("async_mode", False))

    max_side = int(common.get("max_side", 1024))
    quality = int(common.get("quality", 82))

    images = _iter_images(input_dir)
    if not images:
        print(f"[seedance] no images found in {input_dir}")
        return

    print(f"[seedance] processing {len(images)} image(s) from {input_dir}")
    for img_path in images:
        data_uri = image_file_to_data_uri(img_path, max_side=max_side, quality=quality)
        res = client.seedance_i2v_480p(
            image=data_uri,
            prompt=prompt,
            duration=duration,
            camera_fixed=camera_fixed,
            seed=seed,
            enable_sync_mode=not async_mode,
            timeout_s=timeout_s,
        )
        out_url = res.outputs[0]
        out_path = output_dir / f"{_safe_stem(img_path)}.mp4"
        download_to(out_url, out_path, timeout_s=300)
        print(f"[seedance] saved {out_path}")


def run_wan_v2v(client: WaveSpeedClient, cfg: dict, common: dict) -> None:
    if not cfg.get("enabled", False):
        return

    output_dir = Path(cfg.get("output_dir", "generated/wan"))
    output_dir.mkdir(parents=True, exist_ok=True)

    timeout_s = int(cfg.get("timeout_s", 900))
    duration = int(cfg.get("duration", 5))
    strength = float(cfg.get("strength", 0.9))
    seed = int(cfg.get("seed", -1))
    flow_shift = int(cfg.get("flow_shift", 3))
    guidance_scale = int(cfg.get("guidance_scale", 5))
    num_inference_steps = int(cfg.get("num_inference_steps", 30))
    negative_prompt = str(cfg.get("negative_prompt", ""))
    async_mode = bool(common.get("async_mode", False))

    items = cfg.get("items", [])
    if not items:
        print("[wan_v2v] no items in config (add video_url + prompt)")
        return

    print(f"[wan_v2v] processing {len(items)} item(s)")
    for i, item in enumerate(items, start=1):
        video_url = item["video_url"]
        prompt = item["prompt"]
        res = client.wan_v2v_480p(
            video=video_url,
            prompt=prompt,
            duration=duration,
            strength=strength,
            seed=seed,
            flow_shift=flow_shift,
            guidance_scale=guidance_scale,
            num_inference_steps=num_inference_steps,
            negative_prompt=negative_prompt,
            enable_sync_mode=not async_mode,
            timeout_s=timeout_s,
        )
        out_url = res.outputs[0]
        out_path = output_dir / f"wan_{i:03d}.mp4"
        download_to(out_url, out_path, timeout_s=300)
        print(f"[wan_v2v] saved {out_path}")


def _merged_common(common: dict, task: dict) -> dict:
    # Allow per-task overrides for compression/async.
    merged = dict(common)
    for k in ("max_side", "quality", "async_mode"):
        if k in task:
            merged[k] = task[k]
    return merged


def run_task(client: WaveSpeedClient, task: dict, common: dict) -> None:
    if not task.get("enabled", True):
        return
    t = task.get("type")
    name = task.get("name", t or "task")
    task_common = _merged_common(common, task)

    print(f"[task:{name}] type={t}")
    if t == "seedream":
        run_seedream(client, task, task_common)
        return
    if t == "seedance":
        run_seedance(client, task, task_common)
        return
    if t == "wan_v2v":
        run_wan_v2v(client, task, task_common)
        return
    raise WaveSpeedError(f"Unknown task type: {t!r} (task={name})")


def main() -> int:
    # Convenience: if the user only has config.example.json, create config.json once.
    # (No secrets are written here.)
    if not Path("config.json").exists() and Path("config.example.json").exists():
        shutil.copy2("config.example.json", "config.json")
        print("Created config.json from config.example.json. Edit config.json and rerun.")
        return 0

    cfg = _load_config("config.json")
    common = cfg.get("common", {})

    client = WaveSpeedClient()

    # New format: tasks list
    tasks = cfg.get("tasks")
    if isinstance(tasks, list):
        if not tasks:
            print("No tasks in config.json")
            return 0
        for task in tasks:
            if isinstance(task, dict):
                run_task(client, task, common)
        return 0

    # Backward compatible format (seedream/seedance/wan_v2v top-level keys)
    run_seedream(client, cfg.get("seedream", {}), common)
    run_seedance(client, cfg.get("seedance", {}), common)
    run_wan_v2v(client, cfg.get("wan_v2v", {}), common)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except WaveSpeedError as e:
        print(f"WaveSpeedError: {e}")
        raise SystemExit(2)

