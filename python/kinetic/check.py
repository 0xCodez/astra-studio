"""Validate the example cut and create small review JPEGs beside the masters."""
import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops, ImageDraw

from engine import SIZES, frame
from templates.launch import DEFAULT_CONFIG, build

FPS = 30
KEYS = (0, 16, 33, 46, 64, 85, 101, 129, 162, 179, 192, 239)


def check(folder, aspect):
    movie = folder / "launch.mp4"
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(movie)
    ])
    (folder / "probe.json").write_bytes(probe)
    streams = json.loads(probe)["streams"]
    video, = streams
    scene = build(aspect, json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8")))
    count = round(scene.duration * FPS)
    if ((video["width"], video["height"]) != scene.stage.size
            or video["codec_name"] != "h264" or video["pix_fmt"] != "yuv420p"
            or video["avg_frame_rate"] != f"{FPS}/1" or int(video["nb_frames"]) != count
            or float(video["duration"]) != scene.duration):
        raise ValueError(f"Unexpected stream in {movie}")
    if len(list(folder.glob("frame-*.png"))) != count:
        raise ValueError(f"Expected {count} PNGs in {folder}")

    # Resample in a different order, including an in-between and the wipe.
    for index in (129, 33, 64, 0, count - 1):
        sample = frame(scene, index / FPS, FPS)
        with Image.open(folder / f"frame-{index:04d}.png") as saved:
            if ImageChops.difference(sample, saved).getbbox():
                raise ValueError(f"Frame {index} differs in {aspect}")

    columns, width, height = (4, 180, 320) if scene.stage.tall else (3, 320, 180)
    sheet = Image.new("RGB", (width * columns, (height + 12) * (len(KEYS) // columns)))
    draw = ImageDraw.Draw(sheet)
    for tile, index in enumerate(KEYS):
        x, y = tile % columns * width, tile // columns * (height + 12)
        with Image.open(folder / f"frame-{index:04d}.png") as saved:
            sheet.paste(saved.resize((width, height), Image.Resampling.LANCZOS), (x, y))
        draw.text((x + 3, y + height), f"{index / FPS:.2f} s")
    sheet.save(folder / "sheet.jpg", quality=94, subsampling=0)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(movie),
        "-vf", f"select='eq(n,0)+eq(n,{count-1})',scale="
               + ("-2:960" if scene.stage.tall else "960:-2"),
        "-fps_mode", "vfr", "-q:v", "2", str(folder / "edge-%d.jpg")
    ], check=True)
    print(f"{aspect} {count} frames, {scene.duration}s, {FPS} fps, H.264 yuv420p, "
          "5/5 re-rendered frames identical")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path("renders/kinetic/astra-launch"))
    args = parser.parse_args()
    for aspect in SIZES:
        check(args.root / aspect, aspect)
