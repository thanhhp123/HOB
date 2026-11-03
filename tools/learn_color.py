"""Turn a color grading tutorial into material Claude can read.

Downloads subtitles (auto captions as a fallback), chapters and frames,
then tiles contact sheets. The video itself goes to a temp folder and is
deleted unless --keep, so only text and frames land in the style folder.

Usage:
  PY tools/learn_color.py <url|file> <slug> [--every 20] [--at 100 245 ...] [--keep]

A local file picks up <stem>*.srt and yt-dlp's <stem>.info.json (chapters) next to it.

Writes library/color-styles/<slug>/source/:
  transcript.txt   "hh:mm:ss text" per caption
  chapters.json    [{start, title}]
  frames/tNNNN.png full 1080p frames (chapter starts, every N s, --at)
  sheets/sheet_NN.png 2x2 tiles at 960 px, readable for UI numbers
"""
import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

from common import ROOT, run, tool

STYLES = ROOT / "library" / "color-styles"


def ytdlp(args):
    out = run([sys.executable, "-m", "yt_dlp", "--js-runtimes", "node", *args], timeout=1800)
    if out.returncode != 0:
        raise SystemExit(out.stderr.strip()[-1500:])
    return out


def download(url, tmp):
    ytdlp(["--write-subs", "--sub-langs", "en.*,vi.*", "--sub-format", "srt",
           "--write-info-json", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]",
           "--merge-output-format", "mp4", "-o", str(tmp / "video.%(ext)s"), url])
    info = json.loads((tmp / "video.info.json").read_text(encoding="utf-8"))
    subs = sorted(tmp.glob("video.*.srt"))
    if not subs:
        # Auto captions only when no human ones exist.
        ytdlp(["--skip-download", "--write-auto-subs", "--sub-langs", "en,vi",
               "--sub-format", "srt", "-o", str(tmp / "video.%(ext)s"), url])
        subs = sorted(tmp.glob("video.*.srt"))
    return tmp / "video.mp4", info, subs[0] if subs else None


def srt_to_lines(path):
    lines = []
    for block in re.split(r"\n\n+", path.read_text(encoding="utf-8").strip()):
        rows = block.split("\n")
        if len(rows) >= 3:
            lines.append(rows[1][:8] + " " + " ".join(rows[2:]))
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("slug")
    ap.add_argument("--every", type=int, default=20, help="seconds between frames, 0 = off")
    ap.add_argument("--at", type=int, nargs="*", default=[], help="extra frame times in seconds")
    ap.add_argument("--keep", action="store_true", help="keep the video next to the frames")
    a = ap.parse_args()

    out = STYLES / a.slug / "source"
    frames, sheets = out / "frames", out / "sheets"
    frames.mkdir(parents=True, exist_ok=True)
    sheets.mkdir(exist_ok=True)

    tmp = Path(tempfile.mkdtemp(prefix="learn_color_"))
    try:
        if Path(a.source).exists():
            video = Path(a.source)
            # yt-dlp's <stem>.info.json next to the video carries the chapters.
            meta_file = video.with_suffix(".info.json")
            info = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}
            srt = next(iter(sorted(video.parent.glob(video.stem + "*.srt"))), None)
        else:
            video, info, srt = download(a.source, tmp)
        duration = int(float(info.get("duration") or 0)) or int(float(json.loads(run([
            tool("ffprobe"), "-v", "error", "-show_entries", "format=duration",
            "-of", "json", str(video)]).stdout)["format"]["duration"]))

        chapters = [{"start": int(c["start_time"]), "title": c["title"]}
                    for c in info.get("chapters") or []]
        (out / "chapters.json").write_text(json.dumps(chapters, ensure_ascii=False, indent=1),
                                           encoding="utf-8")
        meta = {k: info.get(k) for k in ("title", "uploader", "webpage_url", "duration")}
        meta["description"] = (info.get("description") or "")[:4000]
        (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
        if srt:
            (out / "transcript.txt").write_text("\n".join(srt_to_lines(srt)), encoding="utf-8")
        else:
            print("no captions found: the lesson must come from frames only, or add an .srt next to the video")

        times = {c["start"] + 8 for c in chapters} | set(a.at)
        if a.every:
            times |= set(range(a.every, duration, a.every))
        times = sorted(t for t in times if t < duration)
        for t in times:
            run([tool("ffmpeg"), "-loglevel", "error", "-y", "-ss", str(t), "-i", str(video),
                 "-frames:v", "1", str(frames / f"t{t:04d}.png")], timeout=120)

        # ffmpeg on Windows has no glob input, so number a temp copy.
        seq = tmp / "seq"
        seq.mkdir()
        for i, f in enumerate(sorted(frames.glob("t*.png"))):
            shutil.copy(f, seq / f"s_{i:04d}.png")
        run([tool("ffmpeg"), "-loglevel", "error", "-y", "-i", str(seq / "s_%04d.png"),
             "-vf", "scale=960:-1,tile=2x2", str(sheets / "sheet_%02d.png")], timeout=600)

        if a.keep and video.parent == tmp:
            shutil.move(str(video), out / "video.mp4")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"{out}\n  {len(times)} frames, {len(list(sheets.glob('*.png')))} sheets, "
          f"{len(chapters)} chapters, transcript: {'yes' if srt else 'no'}")
    print("  sheet N holds frames 4N-3..4N in time order; frames/ keeps the full-size ones")


if __name__ == "__main__":
    main()
