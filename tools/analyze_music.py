"""Measure music tracks: tempo, phrases, energy, and beat-snapped cut points.

  analyze_music.py <files-or-folders...> --out index.json
  analyze_music.py <file> --cuts --fps 24 --mode bar --min-shot 1.0 --out cuts.json

Uses the MCP server's beat detector directly, in its own process, because the same
call through the server can hang. Each track has a time limit in the caller's hands:
run this with a timeout. Measurements only: Claude cannot hear the music.
"""
import argparse
import sys

import librosa
import numpy as np

from common import AUDIO_EXT, MCP_SRC, media_files, write_json

sys.path.insert(0, str(MCP_SRC))
from utils import beat_detection  # noqa: E402

ENERGY_STEP = 2.0


def energy_curve(path, duration):
    y, sr = librosa.load(str(path), sr=11025, mono=True)
    hop = int(ENERGY_STEP * sr)
    rms = librosa.feature.rms(y=y, frame_length=hop, hop_length=hop)[0]
    peak = float(rms.max()) or 1.0
    return [round(float(v / peak), 2) for v in rms][: int(duration / ENERGY_STEP) + 1]


def sections(curve):
    """Split the energy curve into quiet/build/loud blocks, for matching to footage."""
    if not curve:
        return []
    low, high = np.percentile(curve, [33, 66])
    label = lambda value: "quiet" if value <= low else ("loud" if value >= high else "mid")
    blocks = []
    for index, value in enumerate(curve):
        name = label(value)
        if blocks and blocks[-1]["level"] == name:
            blocks[-1]["end"] = round((index + 1) * ENERGY_STEP, 1)
        else:
            blocks.append({"level": name, "start": round(index * ENERGY_STEP, 1),
                           "end": round((index + 1) * ENERGY_STEP, 1)})
    return blocks


def analyze(path):
    detected = beat_detection.detect_beats(str(path))
    if not detected.get("success"):
        return {"path": str(path), "error": detected.get("error")}
    beats = detected["beats"]
    # Spacing across the whole track beats librosa's estimate, which is quantised.
    spacing = (beats[-1] - beats[0]) / (len(beats) - 1) if len(beats) > 1 else 0
    curve = energy_curve(path, detected["duration_seconds"])
    return {
        "path": str(path),
        "duration": detected["duration_seconds"],
        "bpm": round(60 / spacing, 1) if spacing else None,
        "confidence": detected["confidence"]["band"],
        "beats": beats,
        "energy_every_2s": curve,
        "sections": sections(curve),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--out", required=True)
    parser.add_argument("--cuts", action="store_true")
    parser.add_argument("--fps", type=float, default=24.0)
    parser.add_argument("--mode", choices=["beat", "bar", "phrase"], default="bar")
    parser.add_argument("--min-shot", type=float, default=0.0)
    parser.add_argument("--beat-offset", type=int, default=0)
    parser.add_argument("--bars-per-phrase", type=int, default=4)
    args = parser.parse_args()

    tracks = media_files(args.inputs, AUDIO_EXT)
    if args.cuts:
        if len(tracks) != 1:
            raise SystemExit("--cuts takes one track.")
        track = analyze(tracks[0])
        if "error" in track:
            raise SystemExit(track["error"])
        plan = beat_detection.plan_beat_cuts(
            track["beats"], fps=args.fps, mode=args.mode, beat_offset=args.beat_offset,
            bars_per_phrase=args.bars_per_phrase, min_shot_seconds=args.min_shot,
        )
        result = {"track": str(tracks[0]), "bpm": track["bpm"], "confidence": track["confidence"],
                  "fps": args.fps, "mode": args.mode, "duration": track["duration"],
                  "cut_frames": plan["cut_frames"], "cut_times": plan["cut_times"]}
        write_json(args.out, result)
        print(f"{plan['cut_count']} cuts on {args.mode}, {track['bpm']} BPM "
              f"({track['confidence']}): {args.out}")
        return

    report = []
    for path in tracks:
        report.append(analyze(path))
        row = report[-1]
        print(f"{path.name}: {row.get('bpm')} BPM, {row.get('duration')}s, "
              f"{row.get('confidence', row.get('error'))}")
    write_json(args.out, report)


if __name__ == "__main__":
    main()
