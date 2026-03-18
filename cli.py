import argparse
from pathlib import Path

from wavespeed_client import (
    WaveSpeedClient,
    WaveSpeedError,
    default_generated_path,
    download_to,
    image_file_to_data_uri,
)


def _is_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


def cmd_seedream(args: argparse.Namespace) -> int:
    client = WaveSpeedClient()
    if _is_url(args.image):
        image_ref = args.image
    else:
        image_ref = image_file_to_data_uri(
            args.image, max_side=args.max_side, quality=args.quality
        )

    res = client.seedream_edit(
        images=[image_ref],
        prompt=args.prompt,
        enable_sync_mode=not args.async_mode,
        size=args.size,
        timeout_s=args.timeout,
    )
    out_url = res.outputs[0]
    out_path = Path(args.out) if args.out else default_generated_path(args.image)
    download_to(out_url, out_path)
    print(str(out_path))
    return 0


def cmd_seedance(args: argparse.Namespace) -> int:
    client = WaveSpeedClient()
    if _is_url(args.image):
        image_ref = args.image
    else:
        image_ref = image_file_to_data_uri(
            args.image, max_side=args.max_side, quality=args.quality
        )

    res = client.seedance_i2v_480p(
        image=image_ref,
        prompt=args.prompt,
        duration=args.duration,
        camera_fixed=args.camera_fixed,
        seed=args.seed,
        enable_sync_mode=not args.async_mode,
        timeout_s=args.timeout,
    )
    out_url = res.outputs[0]
    out_path = Path(args.out) if args.out else (Path("generated") / "seedance.mp4")
    download_to(out_url, out_path, timeout_s=300)
    print(str(out_path))
    return 0


def cmd_wan(args: argparse.Namespace) -> int:
    client = WaveSpeedClient()
    res = client.wan_v2v_480p(
        video=args.video,
        prompt=args.prompt,
        duration=args.duration,
        strength=args.strength,
        seed=args.seed,
        flow_shift=args.flow_shift,
        guidance_scale=args.guidance_scale,
        num_inference_steps=args.steps,
        negative_prompt=args.negative_prompt,
        enable_sync_mode=not args.async_mode,
        timeout_s=args.timeout,
    )
    out_url = res.outputs[0]
    out_path = Path(args.out) if args.out else (Path("generated") / "wan.mp4")
    download_to(out_url, out_path, timeout_s=300)
    print(str(out_path))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="WaveSpeed small CLI (Python)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s1 = sub.add_parser("seedream", help="Image edit (seedream-v4.5/edit)")
    s1.add_argument("--image", required=True, help="Local path or https URL")
    s1.add_argument("--prompt", required=True)
    s1.add_argument("--size", default=None, help='Optional, e.g. "2304*1728"')
    s1.add_argument("--timeout", type=int, default=600)
    s1.add_argument("--async-mode", action="store_true", help="Poll task id if returned")
    s1.add_argument("--max-side", type=int, default=1024)
    s1.add_argument("--quality", type=int, default=82)
    s1.add_argument("--out", default=None, help="Output path (default generated/...)")
    s1.set_defaults(func=cmd_seedream)

    s2 = sub.add_parser("seedance", help="Image to video (seedance i2v 480p)")
    s2.add_argument("--image", required=True, help="Local path or https URL")
    s2.add_argument("--prompt", required=True)
    s2.add_argument("--duration", type=int, default=5)
    s2.add_argument("--camera-fixed", action="store_true")
    s2.add_argument("--seed", type=int, default=-1)
    s2.add_argument("--timeout", type=int, default=900)
    s2.add_argument("--async-mode", action="store_true", help="Poll task id if returned")
    s2.add_argument("--max-side", type=int, default=1024)
    s2.add_argument("--quality", type=int, default=82)
    s2.add_argument("--out", default=None, help="Output path (default generated/seedance.mp4)")
    s2.set_defaults(func=cmd_seedance)

    s3 = sub.add_parser("wan", help="Video to video (wan v2v 480p)")
    s3.add_argument("--video", required=True, help="https URL to input video")
    s3.add_argument("--prompt", required=True)
    s3.add_argument("--duration", type=int, default=5)
    s3.add_argument("--strength", type=float, default=0.9)
    s3.add_argument("--seed", type=int, default=-1)
    s3.add_argument("--flow-shift", type=int, default=3)
    s3.add_argument("--guidance-scale", type=int, default=5)
    s3.add_argument("--steps", type=int, default=30)
    s3.add_argument("--negative-prompt", default="")
    s3.add_argument("--timeout", type=int, default=900)
    s3.add_argument("--async-mode", action="store_true", help="Poll task id if returned")
    s3.add_argument("--out", default=None, help="Output path (default generated/wan.mp4)")
    s3.set_defaults(func=cmd_wan)

    args = p.parse_args()
    try:
        return args.func(args)
    except WaveSpeedError as e:
        print(f"WaveSpeedError: {e}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

