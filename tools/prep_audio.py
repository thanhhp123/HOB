"""Bake trim, gain and fades into an audio copy.

Needed because Resolve ignores scripted Volume/Pan writes, and fades need 21.1+.

  prep_audio.py <in> <out.wav> [--start S] [--length S] [--gain DB]
                               [--lufs -14] [--fade-in S] [--fade-out S]
"""
import argparse
from pathlib import Path

from common import probe, run, tool


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output")
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--length", type=float)
    parser.add_argument("--gain", type=float)
    parser.add_argument("--lufs", type=float)
    parser.add_argument("--fade-in", type=float, default=0.0)
    parser.add_argument("--fade-out", type=float, default=0.0)
    args = parser.parse_args()

    length = args.length or probe(args.source)["duration"] - args.start
    filters = []
    if args.lufs is not None:
        filters.append(f"loudnorm=I={args.lufs}:TP=-1.5:LRA=11")
    if args.gain is not None:
        filters.append(f"volume={args.gain}dB")
    if args.fade_in:
        filters.append(f"afade=t=in:st=0:d={args.fade_in}")
    if args.fade_out:
        filters.append(f"afade=t=out:st={max(length - args.fade_out, 0)}:d={args.fade_out}")

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    command = [tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
               "-ss", str(args.start), "-t", str(length), "-i", args.source]
    if filters:
        command += ["-af", ",".join(filters)]
    command += ["-ar", "48000", "-c:a", "pcm_s24le", args.output]
    result = run(command, timeout=600)
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip())
    print(f"{args.output}: {probe(args.output)['duration']}s")


if __name__ == "__main__":
    main()
