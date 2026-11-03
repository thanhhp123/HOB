"""Check a rendered file against the delivery spec and pull frames to look at.

  qc_render.py <file> [--width 1920] [--height 1080] [--fps 24] [--seconds 60]
                      [--frames-dir <dir>] [--samples 6] [--no-audio]

--no-audio is for a video that has no sound on purpose. Exit code 1 means the file
failed, so never report a delivery without running this. A black stretch that is not
the whole video is only a warning, because it may be a deliberate fade.
"""
import argparse
import re
from pathlib import Path

from common import probe, run, tool

MOSTLY_BLACK = 0.9


def black_ranges(path):
    result = run([
        tool("ffmpeg"), "-hide_banner", "-i", str(path), "-vf",
        "blackdetect=d=0.04:pix_th=0.05", "-an", "-f", "null", "-",
    ], timeout=1800)
    return [line.split("]", 1)[1].strip() for line in result.stderr.splitlines()
            if "black_start" in line]


def black_seconds(ranges):
    return sum(float(re.search(r"black_duration:([\d.]+)", line).group(1)) for line in ranges)


def loudness(path):
    result = run([
        tool("ffmpeg"), "-hide_banner", "-i", str(path), "-vn", "-af",
        "loudnorm=print_format=summary", "-f", "null", "-",
    ], timeout=1800)
    return next((line.split(":", 1)[1].strip() for line in result.stderr.splitlines()
                 if line.startswith("Input Integrated")), "unknown")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=float)
    parser.add_argument("--seconds", type=float)
    parser.add_argument("--frames-dir")
    parser.add_argument("--samples", type=int, default=6)
    parser.add_argument("--no-audio", action="store_true")
    args = parser.parse_args()

    info = probe(args.file)
    problems = []
    if "width" not in info:
        raise SystemExit("FAIL: no video stream.")
    if (info["width"], info["height"]) != (args.width, args.height):
        problems.append(f"resolution {info['width']}x{info['height']}")
    if args.fps and abs(info["fps"] - args.fps) > 0.01:
        problems.append(f"fps {info['fps']}")
    if args.seconds and abs(info["duration"] - args.seconds) > 0.1:
        problems.append(f"duration {info['duration']}s, expected {args.seconds}s")
    if not info["has_audio"] and not args.no_audio:
        problems.append("no audio stream")
    level = loudness(args.file) if info["has_audio"] else "n/a"
    if info["has_audio"] and not args.no_audio and level.lower().startswith(("-inf", "unknown")):
        problems.append(f"audio is silent or unreadable (loudness {level})")
    black = black_ranges(args.file)
    if black_seconds(black) >= info["duration"] * MOSTLY_BLACK:
        problems.append(f"video is black for {black_seconds(black):.1f}s of {info['duration']}s")

    print(f"{info['width']}x{info['height']} {info['fps']}fps {info['codec']} "
          f"{info['duration']}s, loudness {level}")
    for line in black:
        print(f"WARNING black: {line}")
    if args.frames_dir:
        folder = Path(args.frames_dir)
        folder.mkdir(parents=True, exist_ok=True)
        for index in range(args.samples):
            moment = info["duration"] * (index + 0.5) / args.samples
            run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-ss", str(moment),
                 "-i", args.file, "-frames:v", "1", "-vf", "scale=640:-2", "-q:v", "3",
                 str(folder / f"qc_{index:02d}_{moment:.2f}s.jpg")], timeout=120)
        print(f"frames: {folder}")
    if problems:
        raise SystemExit("FAIL: " + "; ".join(problems))
    print("PASS")


if __name__ == "__main__":
    main()
