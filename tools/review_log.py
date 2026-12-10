"""Check a shot log written by an Orca worker against scan.json.

  review_log.py <log.json> --scan <scan.json> --clips a,b,c [--out issues.md] [--sample 5]

Prints OK when the log passes every check. Otherwise prints one line per problem, writes
them to --out as the critique to send back, and exits 1. --sample lists clips worth
opening by eye: the best segments, high scores on flagged shots, and rejected clips.
"""
import argparse
import json
import sys
from pathlib import Path

from common import write_json  # noqa: F401  (keeps stdout in UTF-8)

ENUMS = {
    "time_of_day": {"day", "golden", "blue", "night", "indoor"},
    "shot_size": {"wide", "medium", "close", "detail"},
    "angle": {"eye", "high", "low", "top", "pov"},
    "camera": {"static", "pan", "tilt", "walk", "vehicle", "handheld"},
}
TEXT = ("description", "subject", "location")
FLAGS = {"dark", "bright", "soft", "unstable"}
EDGE, MIN_LENGTH = 0.5, 1.0
EPS = 0.01


def number(value):
    """value as a float, or None if the worker wrote something other than a number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def allowed(value, values):
    return isinstance(value, str) and value in values


def check_segment(name, index, seg, clip):
    where = f"{name} đoạn {index + 1}"
    if not isinstance(seg, dict):
        return [f"{where}: mỗi đoạn phải là một object"]
    problems = []
    start, end = number(seg.get("in_seconds")), number(seg.get("out_seconds"))
    if start is None or end is None:
        return [f"{where}: in_seconds/out_seconds phải là số giây, dùng dấu chấm thập phân "
                f"(đang là {seg.get('in_seconds')!r}, {seg.get('out_seconds')!r})"]
    score = seg.get("score")
    if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 10:
        problems.append(f"{where}: score phải là số nguyên 1-10, đang là {score!r}")
    tag = str(seg.get("tag", "")).strip()
    if not tag or " " in tag:
        problems.append(f"{where}: tag phải là đúng một từ, đang là {tag!r}")
    for key in ("shot_size", "angle"):
        if not allowed(seg.get(key), ENUMS[key]):
            problems.append(f"{where}: {key} = {seg.get(key)!r}, chỉ nhận {'|'.join(sorted(ENUMS[key]))}")
    if not str(seg.get("reason", "")).strip():
        problems.append(f"{where}: thiếu reason")
    if end - start < MIN_LENGTH - EPS:
        problems.append(f"{where}: dài {end - start:.2f}s, cần ít nhất {MIN_LENGTH}s")
    shot = next((s for s in clip["shots"] if s["start"] - EPS <= start < s["end"]), None)
    if shot is None:
        problems.append(f"{where}: in {start}s nằm ngoài clip (dài {clip['duration']}s)")
        return problems
    if end > shot["end"] + EPS:
        problems.append(f"{where}: {start}-{end}s vượt qua điểm cắt ở {shot['end']}s, "
                        f"phải nằm trọn trong shot {shot['start']}-{shot['end']}s")
    elif start < shot["start"] + EDGE - EPS or end > shot["end"] - EDGE + EPS:
        problems.append(f"{where}: {start}-{end}s cách mép shot {shot['start']}-{shot['end']}s "
                        f"chưa đủ {EDGE}s")
    touched = {f for s in clip["shots"] if s["start"] < end and start < s["end"]
               for f in s["flags"]} & FLAGS
    if touched and not str(seg.get("flag_note", "")).strip():
        problems.append(f"{where}: chạm shot có cờ {', '.join(sorted(touched))} "
                        "nhưng thiếu flag_note")
    return problems


def check_entry(entry, clip):
    name = entry.get("name", "?")
    problems = []
    for key in TEXT:
        if not str(entry.get(key, "")).strip():
            problems.append(f"{name}: thiếu {key}")
    for key, values in ENUMS.items():
        if not allowed(entry.get(key), values):
            problems.append(f"{name}: {key} = {entry.get(key)!r}, chỉ nhận {'|'.join(sorted(values))}")
    segments = entry.get("segments")
    if not isinstance(segments, list):
        return problems + [f"{name}: segments phải là mảng"]
    if entry.get("usable") is False:
        if segments:
            problems.append(f"{name}: usable là false nhưng vẫn có segments")
        if not str(entry.get("reject_reason", "")).strip():
            problems.append(f"{name}: usable là false nhưng thiếu reject_reason")
        return problems
    if entry.get("usable") is not True:
        problems.append(f"{name}: usable phải là true hoặc false")
    if not segments:
        problems.append(f"{name}: usable là true nhưng không có đoạn nào")
    for index, seg in enumerate(segments):
        problems += check_segment(name, index, seg, clip)
    times = [(number(s.get("in_seconds")), number(s.get("out_seconds")))
             for s in segments if isinstance(s, dict)]
    ordered = sorted((a, b) for a, b in times if a is not None and b is not None)
    for (a0, a1), (b0, b1) in zip(ordered, ordered[1:]):
        if b0 < a1 - EPS:
            problems.append(f"{name}: đoạn {a0}-{a1}s và {b0}-{b1}s chồng nhau")
    return problems


def review(log_path, scan, clips):
    try:
        log = json.loads(Path(log_path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"Chưa có file {log_path}"], []
    except json.JSONDecodeError as error:
        return [f"{log_path} không phải JSON hợp lệ: {error}"], []
    if not isinstance(log, list):
        return ["File log phải là JSON array"], []
    by_name = {c["name"]: c for c in scan}
    problems, seen = [], []
    for entry in log:
        name = entry.get("name") if isinstance(entry, dict) else None
        if name not in clips:
            problems.append(f"Có clip không được giao hoặc sai tên: {name!r}")
            continue
        if name in seen:
            problems.append(f"{name}: xuất hiện nhiều lần")
            continue
        seen.append(name)
        problems += check_entry(entry, by_name[name])
    missing = [c for c in clips if c not in seen]
    if missing:
        problems.append(f"Thiếu log cho {len(missing)} clip: {', '.join(missing)}")
    return problems, log


def sample(log, scan, clips, count):
    """Clips most worth checking by eye, in order of how much a mistake would cost."""
    by_name = {c["name"]: c for c in scan}
    log = [e for e in log if isinstance(e, dict) and isinstance(e.get("name"), str)
           and e["name"] in clips]
    picks = []

    def add(name, why):
        if name not in [p[0] for p in picks] and len(picks) < count:
            picks.append((name, why))

    segments = [(number(s.get("score")) or 0, e["name"], s) for e in log
                if isinstance(e.get("segments"), list) for s in e["segments"] if isinstance(s, dict)]
    for score, name, seg in sorted(segments, key=lambda x: -x[0]):
        start, end = number(seg.get("in_seconds")), number(seg.get("out_seconds"))
        if start is None or end is None:
            continue
        flagged = {f for s in by_name[name].get("shots", [])
                   if s["start"] < end and start < s["end"] for f in s["flags"]}
        if flagged and score >= 7:
            add(name, f"điểm {score:g} trên shot có cờ {', '.join(sorted(flagged))}")
    for score, name, _ in sorted(segments, key=lambda x: -x[0])[:2]:
        add(name, f"điểm cao nhất ({score:g})")
    for entry in log:
        if entry.get("usable") is False:
            add(entry["name"], "bị loại: " + str(entry.get("reject_reason", ""))[:60])
    return picks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log")
    parser.add_argument("--scan", required=True)
    parser.add_argument("--clips", required=True, help="comma-separated clip names")
    parser.add_argument("--out")
    parser.add_argument("--sample", type=int, default=0)
    args = parser.parse_args()

    scan = json.loads(Path(args.scan).read_text(encoding="utf-8"))
    clips = [c for c in args.clips.split(",") if c]
    unknown = [c for c in clips if c not in {s["name"] for s in scan}]
    if unknown:
        raise SystemExit(f"Not in scan.json: {', '.join(unknown)}")
    problems, log = review(args.log, scan, clips)
    if args.out:
        Path(args.out).write_text("\n".join(f"- {p}" for p in problems) + "\n", encoding="utf-8")
    if problems:
        print("\n".join(problems))
    else:
        print("OK")
    if args.sample and log:
        sheets = {c["name"]: c["sheet"] for c in scan}
        print("Nên xem bằng mắt:")
        for name, why in sample(log, scan, clips, args.sample):
            print(f"  {name}: {why} ({sheets.get(name)})")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
