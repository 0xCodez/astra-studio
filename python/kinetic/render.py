"""Render an indexed sequence and encode only the frames of this run."""
import argparse
from importlib import import_module
import json
from pathlib import Path
import shutil
import subprocess
import time

from engine import SIZES, frame

TEMPLATES = Path(__file__).resolve().parent / "templates"


def encode(folder, fps, count, name):
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-framerate", str(fps), "-start_number", "0", "-i", str(folder / "frame-%04d.png"),
        "-frames:v", str(count), "-an", "-c:v", "libx264", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(folder / f"{name}.mp4")
    ], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    names = sorted(p.stem for p in TEMPLATES.glob("*.py") if not p.stem.startswith("_"))
    parser.add_argument("template", choices=names)
    parser.add_argument("--config", type=Path, help="override template JSON")
    parser.add_argument("--aspect", choices=SIZES, default="16x9")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--samples", type=int, default=4, help="shutter samples, 1 disables blur")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not shutil.which("ffmpeg"):
        parser.error("ffmpeg with libx264 must be on PATH")
    if args.fps <= 0 or not 1 <= args.samples <= 64:
        parser.error("fps must be positive and samples must be in [1, 64]")
    start = time.perf_counter()
    template = import_module(f"templates.{args.template}")
    config = json.loads((args.config or template.DEFAULT_CONFIG).read_text(encoding="utf-8"))
    scene = template.build(args.aspect, config)
    count = round(scene.duration * args.fps)
    args.out.mkdir(parents=True, exist_ok=True)
    for index in range(count):
        image = frame(scene, index / args.fps, args.fps, args.samples)
        image.save(args.out / f"frame-{index:04d}.png", compress_level=1)
        if (index + 1) % args.fps == 0:
            print(f"{args.aspect} {index+1}/{count}", flush=True)
    rendered = time.perf_counter()
    encode(args.out, args.fps, count, args.template)
    finished = time.perf_counter()
    print(f"PNG {rendered-start:.3f}s ({(rendered-start)/count:.4f}s/frame), "
          f"encode {finished-rendered:.3f}s, total {finished-start:.3f}s "
          f"({(finished-start)/count:.4f}s/frame)")


if __name__ == "__main__":
    main()
