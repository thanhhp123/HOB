"""Measure footage and build contact sheets so Claude can pre-screen it cheaply.

  scan_footage.py <files-or-folders...> --out <dir> [--rate 2] [--cells 24]

Point it at the source footage: 1/8 proxies are too small to judge framing or focus.
For each clip it writes <dir>/<clip>.jpg (a contact sheet) and adds an entry to
<dir>/scan.json: shots split at hard cuts, with brightness, sharpness, motion and flags,
plus the timestamp of every sheet cell. Unreadable clips are skipped and reported.
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

from common import VIDEO_EXT, media_files, probe, run, tool, unique_names, write_json

WIDTH, HEIGHT = 320, 180
COLUMNS = 6
CUT_THRESHOLD = 40.0
DARK, BRIGHT = 30, 225


# ffmpeg 9.0.2 segfaults decoding ProRes HQ with -hwaccel auto, so every call retries
# without it when the first attempt gives nothing.
HWACCEL = (["-hwaccel", "auto"], [])


def read_frames(path, rate):
    for hw in HWACCEL:
        frames = 0
        for frame in decode_frames(path, rate, hw):
            frames += 1
            yield frame
        if frames:
            return


def decode_frames(path, rate, hw):
    command = [
        tool("ffmpeg"), "-hide_banner", "-loglevel", "error", *hw, "-i", str(path),
        "-vf", f"fps={rate},scale={WIDTH}:{HEIGHT},format=gray", "-f", "rawvideo", "-",
    ]
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL)
    size = WIDTH * HEIGHT
    while True:
        chunk = process.stdout.read(size)
        if len(chunk) < size:
            break
        yield np.frombuffer(chunk, dtype=np.uint8).reshape(HEIGHT, WIDTH).astype(np.float32)
    process.wait()


def sharpness(frame):
    lap = (-4 * frame[1:-1, 1:-1] + frame[:-2, 1:-1] + frame[2:, 1:-1]
           + frame[1:-1, :-2] + frame[1:-1, 2:])
    return float(lap.var())


def measure(path, rate):
    rows, previous = [], None
    for index, frame in enumerate(read_frames(path, rate)):
        delta = 0.0 if previous is None else float(np.abs(frame - previous).mean())
        rows.append({"t": index / rate, "luma": float(frame.mean()),
                     "sharp": sharpness(frame), "delta": delta})
        previous = frame
    return rows


def shots(rows, duration):
    if not rows:
        return []
    median_sharp = float(np.median([r["sharp"] for r in rows])) or 1.0
    groups, current = [], [rows[0]]
    for row in rows[1:]:
        if row["delta"] > CUT_THRESHOLD:
            groups.append(current)
            current = []
        current.append(row)
    groups.append(current)

    result = []
    for index, group in enumerate(groups):
        end = groups[index + 1][0]["t"] if index + 1 < len(groups) else duration
        luma = float(np.mean([r["luma"] for r in group]))
        sharp = float(np.median([r["sharp"] for r in group]))
        deltas = [r["delta"] for r in group[1:]] or [0.0]
        motion = float(np.mean(deltas))
        flags = []
        if luma < DARK:
            flags.append("dark")
        if luma > BRIGHT:
            flags.append("bright")
        if sharp < 0.5 * median_sharp:
            flags.append("soft")
        if float(np.std(deltas)) > max(3.0, motion):
            flags.append("unstable")
        result.append({
            "start": round(group[0]["t"], 2), "end": round(end, 2),
            "luma": round(luma, 1), "sharpness": round(sharp, 1),
            "motion": round(motion, 2), "flags": flags,
        })
    return result


def contact_sheet(path, duration, cells, out):
    step = max(duration / cells, 0.5)
    count = min(cells, max(1, int(duration / step)))
    rows = max(1, -(-count // COLUMNS))
    for hw in HWACCEL:
        result = run([
            tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *hw, "-i", str(path),
            "-vf", f"fps=1/{step},scale=320:-2,tile={COLUMNS}x{rows}:padding=4",
            "-frames:v", "1", "-update", "1", "-q:v", "4", str(out),
        ], timeout=600)
        if result.returncode == 0:
            break
    if result.returncode != 0:
        raise SystemExit(f"Contact sheet failed for {path}: {result.stderr.strip()}")
    # The fps filter centres each output frame in its interval.
    return [round((index + 0.5) * step, 2) for index in range(count)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--out", required=True)
    parser.add_argument("--rate", type=float, default=2.0)
    parser.add_argument("--cells", type=int, default=24)
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report_file = out / "scan.json"
    report = json.loads(report_file.read_text(encoding="utf-8")) if report_file.exists() else []
    done = {entry["path"] for entry in report if Path(entry["sheet"]).exists()}
    report = [entry for entry in report if entry["path"] in done]
    skipped = []
    paths = media_files(args.inputs, VIDEO_EXT)
    names = unique_names(paths)
    for path in paths:
        if str(path) in done:
            print(f"{path.name}: already scanned", flush=True)
            continue
        sheet = out / f"{names[path]}.jpg"
        try:
            info = probe(path)
            cell_times = contact_sheet(path, info["duration"], args.cells, sheet)
        except (SystemExit, subprocess.TimeoutExpired):
            skipped.append(names[path])
            print(f"SKIP {path.name}")
            continue
        report.append({
            **info, "name": names[path], "sheet": str(sheet), "sheet_columns": COLUMNS,
            "cell_times": cell_times, "shots": shots(measure(path, args.rate), info["duration"]),
        })
        write_json(report_file, report)
        print(f"{path.name}: {info['duration']}s, {len(report[-1]['shots'])} shots", flush=True)
    write_json(report_file, report)
    print(f"Report: {report_file}, {len(skipped)} skipped: {', '.join(skipped)}")


if __name__ == "__main__":
    main()
