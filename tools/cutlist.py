"""Turn a shot list into clip_infos for media_pool.append_to_timeline.

  cutlist.py <shots.json> --cuts <cuts.json> --out <clip_infos.json>
  cutlist.py <shots.json> --fps 30 --out <clip_infos.json>
  add --selects selects.json to warn about neighbours with the same shot size and angle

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


def framing(shot, selects):
    """shot_size and angle of the select this shot was cut from, or (None, None)."""
    for sel in selects:
        if sel.get("name") != shot.get("name") or sel.get("in_seconds") is None:
            continue
        if sel["in_seconds"] - 0.01 <= shot["in_seconds"] < sel["out_seconds"]:
            return sel.get("shot_size"), sel.get("angle")
    return None, None


def framing_warnings(shots, selects):
    found = [framing(shot, selects) for shot in shots]
    lines = []
    for index, (a, b) in enumerate(zip(found, found[1:])):
        if not a[0] or a[0] != b[0]:
            continue
        same = f"cùng cỡ {a[0]}" + (f" và góc {a[1]}" if a[1] and a[1] == b[1] else "")
        lines.append(f"WARNING cảnh {index + 1} và {index + 2} ({shots[index].get('name')}, "
                     f"{shots[index + 1].get('name')}) {same}")
    unknown = sum(1 for size, _ in found if not size)
    if unknown:
        lines.append(f"{unknown} cảnh không có shot_size trong selects.json, không kiểm được.")
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shots")
    parser.add_argument("--cuts")
    parser.add_argument("--fps", type=float)
    parser.add_argument("--out", required=True)
    parser.add_argument("--selects")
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
    if args.selects:
        with open(args.selects, encoding="utf-8") as file:
            for line in framing_warnings(plan["shots"], json.load(file)):
                print(line)


if __name__ == "__main__":
    main()
