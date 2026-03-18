from __future__ import annotations

import base64
import io
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import requests
from dotenv import load_dotenv
from PIL import Image


WAVESPEED_BASE_URL = "https://api.wavespeed.ai/api/v3"


class WaveSpeedError(RuntimeError):
    pass


@dataclass(frozen=True)
class WaveSpeedResult:
    raw: dict[str, Any]
    outputs: list[str]


def _guess_mime(path: str | Path) -> str:
    ext = str(path).lower()
    if ext.endswith(".png"):
        return "image/png"
    if ext.endswith(".webp"):
        return "image/webp"
    return "image/jpeg"


def image_file_to_data_uri(
    image_path: str | Path,
    *,
    max_side: int = 1024,
    quality: int = 82,
    background: tuple[int, int, int] = (255, 255, 255),
) -> str:
    """
    Load an image, resize (max_side), JPEG-encode, and return a data URI.

    Notes:
    - Base64 itself expands bytes ~33%, but resizing + JPEG quality usually reduces payload a lot.
    - We always emit JPEG data URIs for consistent size/speed.
    """
    p = Path(image_path)
    img = Image.open(p)

    # Flatten alpha onto background so JPEG works
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        bg = Image.new("RGB", img.size, background)
        rgba = img.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
        img = bg
    else:
        img = img.convert("RGB")

    img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _headers(api_key: str) -> dict[str, str]:
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }


def _post_json(
    *,
    url: str,
    api_key: str,
    payload: dict[str, Any],
    timeout_s: int,
) -> dict[str, Any]:
    r = requests.post(url, headers=_headers(api_key), json=payload, timeout=timeout_s)
    try:
        data = r.json()
    except Exception:
        raise WaveSpeedError(f"Non-JSON response ({r.status_code}): {r.text[:500]}")
    if r.status_code >= 400:
        raise WaveSpeedError(f"HTTP {r.status_code}: {data}")
    return data


def _extract_outputs(data: dict[str, Any]) -> list[str]:
    # WaveSpeed responses vary:
    # - sometimes: {"outputs": [...]}
    # - often: {"data": {"outputs": [...]}}
    for container in (data, data.get("data") if isinstance(data.get("data"), dict) else None):
        if not isinstance(container, dict):
            continue
        outs = container.get("outputs")
        if isinstance(outs, list) and all(isinstance(x, str) for x in outs):
            return outs
    return []


def _maybe_task_id(data: dict[str, Any]) -> str | None:
    for container in (data, data.get("data") if isinstance(data.get("data"), dict) else None):
        if not isinstance(container, dict):
            continue
        for k in ("task_id", "taskId", "id"):
            v = container.get(k)
            if isinstance(v, str) and v.strip():
                return v
    return None


def _poll_task(
    *,
    api_key: str,
    task_id: str,
    timeout_s: int,
    poll_every_s: float = 2.0,
) -> dict[str, Any]:
    """
    Best-effort poller. Different WaveSpeed routes may return different shapes;
    we try a couple common result endpoints.
    """
    deadline = time.time() + timeout_s
    candidates = [
        f"{WAVESPEED_BASE_URL}/tasks/{task_id}",
        f"{WAVESPEED_BASE_URL}/task/{task_id}",
        f"{WAVESPEED_BASE_URL}/bytedance/tasks/{task_id}",
    ]

    last: dict[str, Any] | None = None
    while time.time() < deadline:
        for u in candidates:
            try:
                r = requests.get(u, headers=_headers(api_key), timeout=30)
                if r.status_code == 404:
                    continue
                data = r.json()
                last = data
                outs = _extract_outputs(data)
                if outs:
                    return data
                status = str(data.get("status", "")).lower()
                if status in ("failed", "error", "canceled", "cancelled"):
                    raise WaveSpeedError(f"Task {task_id} failed: {data}")
            except WaveSpeedError:
                raise
            except Exception:
                # Keep trying other candidate URLs / next tick
                pass
        time.sleep(poll_every_s)

    raise WaveSpeedError(f"Timed out waiting for task {task_id}. Last={last}")


class WaveSpeedClient:
    def __init__(self, api_key: str | None = None, *, base_url: str = WAVESPEED_BASE_URL):
        load_dotenv()
        self.api_key = api_key or os.getenv("WAVESPEED_API_KEY", "")
        if not self.api_key:
            raise WaveSpeedError("WAVESPEED_API_KEY is not set (env or .env).")
        self.base_url = base_url.rstrip("/")

    def seedream_edit(
        self,
        *,
        images: list[str],
        prompt: str,
        enable_sync_mode: bool = True,
        enable_base64_output: bool = False,
        size: str | None = None,
        timeout_s: int = 600,
    ) -> WaveSpeedResult:
        url = f"{self.base_url}/bytedance/seedream-v4.5/edit"
        payload: dict[str, Any] = {
            "enable_base64_output": enable_base64_output,
            "enable_sync_mode": enable_sync_mode,
            "images": images,
            "prompt": prompt,
        }
        if size:
            payload["size"] = size

        data = _post_json(url=url, api_key=self.api_key, payload=payload, timeout_s=timeout_s)
        outs = _extract_outputs(data)
        if outs:
            return WaveSpeedResult(raw=data, outputs=outs)

        task_id = _maybe_task_id(data)
        if task_id and not enable_sync_mode:
            done = _poll_task(api_key=self.api_key, task_id=task_id, timeout_s=timeout_s)
            outs = _extract_outputs(done)
            if not outs:
                raise WaveSpeedError(f"No outputs after polling task {task_id}: {done}")
            return WaveSpeedResult(raw=done, outputs=outs)

        raise WaveSpeedError(f"Unexpected response (no outputs): {data}")

    def seedance_i2v_480p(
        self,
        *,
        image: str,
        prompt: str,
        duration: int = 5,
        camera_fixed: bool = False,
        seed: int = -1,
        timeout_s: int = 900,
        enable_sync_mode: bool = True,
    ) -> WaveSpeedResult:
        url = f"{self.base_url}/bytedance/seedance-v1-pro-i2v-480p"
        payload: dict[str, Any] = {
            "camera_fixed": camera_fixed,
            "duration": duration,
            "image": image,
            "prompt": prompt,
            "seed": seed,
            "enable_sync_mode": enable_sync_mode,
        }
        data = _post_json(url=url, api_key=self.api_key, payload=payload, timeout_s=timeout_s)
        outs = _extract_outputs(data)
        if outs:
            return WaveSpeedResult(raw=data, outputs=outs)

        task_id = _maybe_task_id(data)
        if task_id and not enable_sync_mode:
            done = _poll_task(api_key=self.api_key, task_id=task_id, timeout_s=timeout_s)
            outs = _extract_outputs(done)
            if not outs:
                raise WaveSpeedError(f"No outputs after polling task {task_id}: {done}")
            return WaveSpeedResult(raw=done, outputs=outs)

        raise WaveSpeedError(f"Unexpected response (no outputs): {data}")

    def wan_v2v_480p(
        self,
        *,
        video: str,
        prompt: str,
        duration: int = 5,
        strength: float = 0.9,
        seed: int = -1,
        flow_shift: int = 3,
        guidance_scale: int = 5,
        num_inference_steps: int = 30,
        negative_prompt: str = "",
        timeout_s: int = 900,
        enable_sync_mode: bool = True,
    ) -> WaveSpeedResult:
        url = f"{self.base_url}/wavespeed-ai/wan-2.1/v2v-480p"
        payload: dict[str, Any] = {
            "duration": duration,
            "flow_shift": flow_shift,
            "guidance_scale": guidance_scale,
            "negative_prompt": negative_prompt,
            "num_inference_steps": num_inference_steps,
            "prompt": prompt,
            "seed": seed,
            "strength": strength,
            "video": video,
            "enable_sync_mode": enable_sync_mode,
        }
        data = _post_json(url=url, api_key=self.api_key, payload=payload, timeout_s=timeout_s)
        outs = _extract_outputs(data)
        if outs:
            return WaveSpeedResult(raw=data, outputs=outs)

        task_id = _maybe_task_id(data)
        if task_id and not enable_sync_mode:
            done = _poll_task(api_key=self.api_key, task_id=task_id, timeout_s=timeout_s)
            outs = _extract_outputs(done)
            if not outs:
                raise WaveSpeedError(f"No outputs after polling task {task_id}: {done}")
            return WaveSpeedResult(raw=done, outputs=outs)

        raise WaveSpeedError(f"Unexpected response (no outputs): {data}")


def download_to(
    url: str,
    out_path: str | Path,
    *,
    timeout_s: int = 120,
) -> Path:
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(url, timeout=timeout_s)
    r.raise_for_status()
    p.write_bytes(r.content)
    return p


def default_generated_path(
    input_path: str | Path,
    *,
    prefix_from: str = "photo_",
    prefix_to: str = "pixar_",
    ext: Literal[".png", ".jpg"] = ".png",
    generated_dir: str | Path = "generated",
) -> Path:
    in_name = Path(input_path).name
    out_name = in_name.replace(prefix_from, prefix_to)
    out_name = str(Path(out_name).with_suffix(ext))
    return Path(generated_dir) / out_name

