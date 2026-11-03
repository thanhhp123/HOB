"""Turn a shot list into clip_infos for media_pool.append_to_timeline.

  cutlist.py <shots.json> --cuts <cuts.json> --out <clip_infos.json>
  cutlist.py <shots.json> --fps 30 --out <clip_infos.json>

shots.json: {"music": {"clip_id": "...", "source_fps": 24},
             "shots": [{"clip_id": "...", "name": "...", "in_seconds": 3.5, "out_seconds": 5.5,
                        "source_seconds": 12.0, "source_fps": 24}, ...]}
source_seconds and source_fps are the duration and fps in footage.json. "music" is optional.

With --cuts, shot i runs from cut i to cut i+1, so N shots need N+1 cuts, the first cut
lands on record frame 0 and the music is trimmed to start there. Without --cuts there is
no music grid and each shot runs for out_seconds - in_seconds.

AppendToTimeline's end_frame is EXCLUSIVE: end = start + length, or every shot comes up
one frame short. A clip at another frame rate fills floor(frames * fps / rate) timeline
frames, so some lengths cannot be reached (24 fps on a 30 fps timeline gives 58 or 60,
never 59). Such a cut moves by one frame and the next shot closes the distance, so the
timeline has no gaps and the error does not add up.
"""
import argparse
import json
import math

from common import write_json


def timeline_frames(frames, rate, fps):
    # The small margin keeps exact multiples from flooring down on float noise.
    return math.floor(frames * fps / rate + 1e-6)


def source_frames(wanted, rate, fps):
    """The source frame count that fills the timeline closest to `wanted` frames."""
    low = math.ceil(wanted * rate / fps - 1e-6)
    return min((k for k in (low - 1, low) if k > 0),
               key=lambda k: abs(timeline_frames(k, rate, fps) - wanted))


def cuts_from_shots(shots, fps):
    frames = [0]
    for shot in shots:
        frames.append(frames[-1] + round((shot["out_seconds"] - shot["in_seconds"]) * fps))
    return {"fps": fps, "cut_frames": frames}


def build(plan, cuts):
    fps = cuts["fps"]
    frames = cuts["cut_frames"]
    shots = plan["shots"]
    if len(frames) < len(shots) + 1:
        raise SystemExit(f"{len(shots)} shots need {len(shots) + 1} cuts, got {len(frames)}.")
    origin = frames[0]
    infos, problems, moved = [], [], 0
    record = 0
    for index, shot in enumerate(shots):
        rate = shot.get("source_fps", fps)
        wanted = frames[index + 1] - origin - record
        start = round(shot["in_seconds"] * rate)
        length = source_frames(wanted, rate, fps)
        stop = start + length
        available = math.floor(shot["source_seconds"] * rate)
        if stop > available:
            problems.append(f"shot {index} ({shot.get('name')}) needs {stop} frames, "
                            f"clip has {available}")
        infos.append({"clip_id": shot["clip_id"], "start_frame": start, "end_frame": stop,
                      "record_frame": record, "track_index": 1, "media_type": 1})
        placed = timeline_frames(length, rate, fps)
        moved += placed != wanted
        record += placed
    if problems:
        raise SystemExit("Shots run past the end of their clip:\n" + "\n".join(problems))

    total = record
    music = plan.get("music")
    if music:
        rate = music.get("source_fps", fps)
        start = round(origin * rate / fps)
        infos.append({"clip_id": music["clip_id"], "start_frame": start,
                      "end_frame": start + round(total * rate / fps),
                      "record_frame": 0, "track_index": 1, "media_type": 2})
    return infos, total, moved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shots")
    parser.add_argument("--cuts")
    parser.add_argument("--fps", type=float)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    with open(args.shots, encoding="utf-8") as file:
        plan = json.load(file)
    if args.cuts:
        with open(args.cuts, encoding="utf-8") as file:
            cuts = json.load(file)
    elif args.fps:
        cuts = cuts_from_shots(plan["shots"], args.fps)
    else:
        raise SystemExit("Pass --cuts, or --fps to use each shot's own length.")
    infos, total, moved = build(plan, cuts)
    write_json(args.out, {"clip_infos": infos, "total_frames": total})
    print(f"{len(plan['shots'])} shots, {total} frames at {cuts['fps']} fps: {args.out}")
    if moved:
        print(f"{moved} cuts moved by a frame: the clip's frame rate cannot reach that length.")


if __name__ == "__main__":
    main()
