"""Token usage per stage, read from Claude Code transcripts.

  tokens.py record <transcript>     Stop hook: count new API calls, print the turn's line
  tokens.py report [<project>]      totals per stage and the last turns
  tokens.py span <transcript> --mark "label=ISO time" ...
                                    totals between time marks, for one-off measurements
  tokens.py ignore <session_id>     stop counting a session (maintenance, not editing)

Every API call is one assistant message with a usage block. Claude Code writes one line
per content block, all with the same message id and the same usage, so calls are counted
once per id. Subagents write their own transcripts in <session>/subagents/. Each call
is filed under the stage that was running at its timestamp (state.py records the times).
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from common import PROJECTS, write_json

FIELDS = ("input", "cache_write", "cache_read", "output")
RECENT_IDS = 50


def parse_time(text):
    moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return moment if moment.tzinfo else moment.astimezone()


def read_calls(path, offset=0, recent=()):
    """API calls in path after offset. Returns (calls, new offset, recent ids)."""
    calls, seen = [], list(recent)
    with open(path, "rb") as file:
        file.seek(offset)
        data = file.read()
    end = data.rfind(b"\n") + 1  # a line still being written is read next time
    for line in data[:end].decode("utf-8", "replace").splitlines():
        if '"usage"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        message = entry.get("message")
        if entry.get("type") != "assistant" or not isinstance(message, dict):
            continue
        usage, key = message.get("usage"), message.get("id") or entry.get("requestId")
        if not usage or key in seen:
            continue
        seen.append(key)
        calls.append({
            "time": parse_time(entry["timestamp"]),
            "input": usage.get("input_tokens", 0),
            "cache_write": usage.get("cache_creation_input_tokens", 0),
            "cache_read": usage.get("cache_read_input_tokens", 0),
            "output": usage.get("output_tokens", 0),
            "subagent": bool(entry.get("isSidechain")),
        })
    return calls, offset + end, seen[-RECENT_IDS:]


def transcripts(main):
    """The session transcript and its subagents' transcripts."""
    main = Path(main)
    return [main] + sorted((main.parent / main.stem / "subagents").glob("*.jsonl"))


def new_bucket():
    return dict.fromkeys(FIELDS, 0) | {"calls": 0, "subagent_calls": 0, "peak_context": 0}


def add(bucket, call):
    for field in FIELDS:
        bucket[field] += call[field]
    bucket["calls"] += 1
    bucket["subagent_calls"] += call["subagent"]
    if not call["subagent"]:
        context = call["input"] + call["cache_write"] + call["cache_read"]
        bucket["peak_context"] = max(bucket["peak_context"], context)


def stage_at(state, moment):
    """Stage running at moment. Projects made before stage times were recorded have none
    for their early stages: a call before the first recorded start belongs to the stage
    before it."""
    started = sorted((parse_time(s["started"]), int(n)) for n, s in state["stages"].items() if s.get("started"))
    earlier = [number for start, number in started if start <= moment]
    if earlier:
        return earlier[-1]
    if started:
        return max(started[0][1] - 1, 1)
    return min(state["stage"], len(state["stages"]))


def short(count):
    if count >= 1_000_000:
        return f"{count / 1_000_000:.2f}M".replace(".", ",")
    if count >= 1_000:
        return f"{count / 1_000:.0f}k"
    return str(count)


def total_in(bucket):
    return bucket["input"] + bucket["cache_write"] + bucket["cache_read"]


def line(bucket):
    cached = bucket["cache_read"] / total_in(bucket) if total_in(bucket) else 0
    sub = f", {bucket['subagent_calls']} subagent" if bucket["subagent_calls"] else ""
    return (f"{bucket['calls']} lệnh API{sub}, vào {short(total_in(bucket))} "
            f"({cached:.0%} cache), ra {short(bucket['output'])}")


def load_log(project):
    path = PROJECTS / project / "tokens.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"offsets": {}, "ignored": [], "stages": {}, "turns": []}


def record(transcript, project_state):
    """Count calls added since the last record. Returns a one-line summary or None."""
    project = project_state["project"]
    log = load_log(project)
    if Path(transcript).stem in log["ignored"]:
        return None
    per_stage = {}
    for path in transcripts(transcript):
        key = str(path)
        mark = log["offsets"].get(key, {"offset": 0, "recent": []})
        calls, offset, recent = read_calls(path, mark["offset"], mark["recent"])
        log["offsets"][key] = {"offset": offset, "recent": recent}
        for call in calls:
            add(per_stage.setdefault(stage_at(project_state, call["time"]), new_bucket()), call)
    if not per_stage:
        write_json(PROJECTS / project / "tokens.json", log)
        return None
    turn = new_bucket()
    for number, bucket in per_stage.items():
        total = log["stages"].setdefault(str(number), new_bucket())
        for field in (*FIELDS, "calls", "subagent_calls"):
            total[field] += bucket[field]
            turn[field] += bucket[field]
        total["peak_context"] = max(total["peak_context"], bucket["peak_context"])
        turn["peak_context"] = max(turn["peak_context"], bucket["peak_context"])
        log["turns"].append({
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "session": Path(transcript).stem, "stage": number, **bucket,
        })
    write_json(PROJECTS / project / "tokens.json", log)
    stages = ", ".join(f"bước {n}: {short(total_in(log['stages'][str(n)]))}" for n in sorted(per_stage))
    return f"Token lượt này: {line(turn)}. Cộng dồn {stages}."


def report(project_state):
    log = load_log(project_state["project"])
    if not log["stages"]:
        print("Chưa có số đo token cho dự án này.")
        return
    import state
    print(f"{'Bước':<14}{'Lệnh':>6}{'Vào':>9}{'Cache':>7}{'Ra':>8}{'Context max':>13}")
    grand = new_bucket()
    for number in sorted(log["stages"], key=int):
        bucket = log["stages"][number]
        name = f"{number}. {state.STAGES.get(int(number), '?')}"
        cached = bucket["cache_read"] / total_in(bucket) if total_in(bucket) else 0
        print(f"{name:<14}{bucket['calls']:>6}{short(total_in(bucket)):>9}{cached:>7.0%}"
              f"{short(bucket['output']):>8}{short(bucket['peak_context']):>13}")
        for field in (*FIELDS, "calls", "subagent_calls"):
            grand[field] += bucket[field]
    print(f"Tổng: {line(grand)}")
    print("\nCác lượt gần nhất:")
    for turn in log["turns"][-10:]:
        print(f"  {turn['time'][:16]} bước {turn['stage']}: {line(turn)}, context max {short(turn['peak_context'])}")


def span(transcript, marks):
    """Totals per labelled period. marks: [(label, start time)], each period ends at the next."""
    periods = sorted((parse_time(moment), label) for label, moment in marks)
    buckets = {label: new_bucket() for _, label in periods}
    for path in transcripts(transcript):
        for call in read_calls(path)[0]:
            current = [label for start, label in periods if start <= call["time"]]
            if current:
                add(buckets[current[-1]], call)
    for _, label in periods:
        bucket = buckets[label]
        print(f"{label}: {line(bucket)}, context max {short(bucket['peak_context'])}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("record").add_argument("transcript")
    sub.add_parser("report").add_argument("project", nargs="?")
    spans = sub.add_parser("span")
    spans.add_argument("transcript")
    spans.add_argument("--mark", action="append", required=True, help='"label=2026-11-03T06:30:00Z"')
    sub.add_parser("ignore").add_argument("session_id")
    args = parser.parse_args()

    import state
    if args.command == "span":
        span(args.transcript, [mark.split("=", 1) for mark in args.mark])
    elif args.command == "report":
        report(state.load(args.project))
    elif args.command == "record":
        summary = record(args.transcript, state.load())
        if summary:
            print(summary)
    elif args.command == "ignore":
        project = state.load()["project"]
        log = load_log(project)
        if args.session_id not in log["ignored"]:
            log["ignored"].append(args.session_id)
        write_json(PROJECTS / project / "tokens.json", log)
        print(f"Bỏ qua phiên {args.session_id} khi đếm token của {project}.")


if __name__ == "__main__":
    main()
