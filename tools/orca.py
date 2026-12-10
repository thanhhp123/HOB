"""Hand frame-viewing work to Orca workers, then review their work.

  orca.py [--dir D] [--kind K] prepare [...]   write the spec(s) for one kind of work
  orca.py [--dir D] [--kind K] start [--max 3] [--force]  start pending work as Orca workers
  orca.py [--dir D] [--kind K] wait [--minutes 30]        block until a worker reports; record it
  orca.py [--dir D] [--kind K] review <n>      machine-check the result, list what to eyeball
  orca.py [--dir D] [--kind K] send <n> <critique.md> [--tags a,b]  send a critique (2 rounds max)
  orca.py [--dir D] [--kind K] reply <n> <answer.md>  answer a worker's question
  orca.py [--dir D] [--kind K] retry <n>       put a failed or escalated group back to pending
  orca.py [--dir D] [--kind K] fallback <n>    give the work to footage-scout (log) or Claude
  orca.py [--dir D] [--kind K] accept <n> [--by orca|claude|footage-scout]
  orca.py [--dir D] merge                      log only: build selects.json and log.json
  orca.py [--dir D] status | stats | cleanup | quota

Kinds (default log):
  log     stage 3, shot log of every clip, in groups      prepare [--group 25]
  brief   stage 3, draft brief from contact sheets         prepare [--sample 40] [--notes f]
  frames  stage 6, exported frames show the right clip     prepare [--frames-dir color/frames]
  titles  stage 7, spelling and safe area of the titles    prepare [--titles titles.json] [--frames-dir titles/frames]
  qc      stage 8, QC frames of the final render           prepare [--frames-dir qc]
  music   stage 4, find licensed music that fits the brief  prepare [--notes f] [--length 15-20]

D defaults to duAn/<current project>. State lives in a JSON file per kind (scan/orca.json for
log, orca/<kind>.json for the rest) so the work survives /clear. Rounds and problem types
go to D/orca_stats.json. Workers run Antigravity with gemini-4-neon-high on this machine.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from common import PROJECTS, ROOT, write_json

ORCA = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "orca" / "resources" / "bin" / "orca.exe"
AGENT, MODEL = "antigravity", "gemini-4-neon-high"
MAX_ROUNDS = 2
MAX_STARTS = 2
QUOTA_LIMIT = 80
ACTIVE = ("running", "revising", "asked")
SPECS = ROOT / ".claude" / "skills" / "edit" / "orca"
PY = Path(sys.executable)
KINDS = {
    "log": {"state": "scan/orca.json", "folder": "scan/orca", "spec": "log-spec.md",
            "title": "Log cảnh nhóm {n}"},
    "brief": {"state": "orca/brief.json", "folder": "orca/brief", "spec": "brief-spec.md",
              "out": "orca/brief_draft.json", "title": "Nháp brief"},
    "frames": {"state": "orca/frames.json", "folder": "orca/frames", "spec": "frames-spec.md",
               "out": "orca/frames_check.json", "title": "Soát frame màu"},
    "titles": {"state": "orca/titles.json", "folder": "orca/titles", "spec": "titles-spec.md",
               "out": "orca/titles_check.json", "title": "Soát chữ"},
    "qc": {"state": "orca/qc.json", "folder": "orca/qc", "spec": "qc-spec.md",
           "out": "orca/qc_check.json", "title": "Soát frame QC"},
    "music": {"state": "orca/music.json", "folder": "orca/music", "spec": "music-spec.md",
              "out": "orca/music_candidates.json", "title": "Tìm nhạc"},
}
# Problem types for orca_stats.json, matched against the checkers' lines in order.
CATEGORIES = [
    ("JSON hỏng", ("không phải JSON", "phải là JSON", "Chưa có file")),
    ("thiếu mục", ("Thiếu log", "Thiếu kết quả", "Thiếu mục")),
    ("sai tên", ("không được giao", "sai tên", "không có trong")),
    ("trùng mục", ("nhiều lần",)),
    ("số giây sai kiểu", ("phải là số giây",)),
    ("vượt điểm cắt", ("vượt qua điểm cắt", "nằm ngoài clip")),
    ("sát mép shot", ("cách mép",)),
    ("đoạn quá ngắn", ("cần ít nhất",)),
    ("đoạn chồng nhau", ("chồng nhau",)),
    ("thiếu flag_note", ("flag_note",)),
    ("giấy phép", ("license", "attribution")),
    ("link/file nhạc", ("url", "file ")),
    ("score", ("score",)),
    ("tag", ("tag phải",)),
    ("cỡ cảnh/góc máy", ("shot_size", "angle")),
    ("giá trị ngoài danh sách", ("chỉ nhận",)),
    ("usable/reject", ("usable",)),
    ("thiếu trường", ("thiếu ", "phải có", "để trống")),
]


def project_dir(arg):
    if arg:
        return Path(arg).resolve()
    sys.path.insert(0, str(ROOT / "tools"))
    from state import current_project
    return PROJECTS / current_project()


def state_path(base, kind):
    return base / KINDS[kind]["state"]


def folder(base, kind):
    return base / KINDS[kind]["folder"]


def load(base, kind):
    path = state_path(base, kind)
    if not path.exists():
        raise SystemExit(f"No {path}. Run: orca.py --kind {kind} prepare")
    return json.loads(path.read_text(encoding="utf-8"))


def save(base, kind, state):
    write_json(state_path(base, kind), state)


def group(state, number):
    for g in state["groups"]:
        if g["n"] == number:
            return g
    raise SystemExit(f"No group {number}")


def require(g, *statuses):
    if g["status"] not in statuses:
        raise SystemExit(f"Group {g['n']} is {g['status']}, needs {' or '.join(statuses)}.")


def ps_quote(text):
    return "'" + str(text).replace("'", "''") + "'"


def out_path(base, g):
    return base / "scan" / g["log"] if "log" in g else base / g["out"]


def check_args(base, kind, g):
    if kind == "log":
        scan = base / "scan"
        return [ROOT / "tools" / "review_log.py", out_path(base, g), "--scan", scan / "scan.json",
                "--clips", ",".join(g["clips"])]
    return [ROOT / "tools" / "review_orca.py", kind, out_path(base, g), *g["inputs"]]


def check_command(base, kind, g):
    """The self-check as one PowerShell line, every argument quoted."""
    return "& " + " ".join(ps_quote(a) for a in [PY, *check_args(base, kind, g)])


def run_check(base, kind, g, *extra):
    return subprocess.run([str(a) for a in (PY, *check_args(base, kind, g), *extra)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def orca(*args, timeout=None, local=True):
    if not ORCA.exists():
        raise SystemExit(f"Orca CLI not found at {ORCA}")
    extra = ["--environment", "local"] if local else []
    out = subprocess.run([str(ORCA), *args, *extra, "--json"],
                         stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=timeout)
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"orca {' '.join(args[:2])} failed ({out.returncode}): "
                         f"{(out.stdout or out.stderr).strip()[:500]}")


# ---------------------------------------------------------------- stats

def categorize(line):
    for name, needles in CATEGORIES:
        if any(n in line for n in needles):
            return name
    return "khác"


def record(base, kind, g, event, **fields):
    path = base / "orca_stats.json"
    stats = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"events": []}
    stats["events"].append({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": kind,
                            "group": g["n"], "round": g["rounds"], "event": event, **fields})
    write_json(path, stats)


# ---------------------------------------------------------------- prepare

def sample_evenly(names, count):
    if len(names) <= count:
        return list(names)
    return [names[int(i * len(names) / count)] for i in range(count)]


def read_scan(base):
    scan_file = base / "scan" / "scan.json"
    if not scan_file.exists():
        raise SystemExit(f"Missing {scan_file}")
    names = [c["name"] for c in json.loads(scan_file.read_text(encoding="utf-8"))]
    if not names:
        raise SystemExit(f"{scan_file} has no clips.")
    commas = [n for n in names if "," in n]
    if commas:
        raise SystemExit(f"Clip names with a comma are not supported: {', '.join(commas)}")
    return scan_file, names


def images(path, *patterns):
    path = Path(path)
    if not path.is_dir():
        raise SystemExit(f"No folder {path}")
    found = sorted({p for pattern in patterns for p in path.glob(pattern)})
    if not found:
        raise SystemExit(f"No {' or '.join(patterns)} in {path}")
    return found


def prepare_log(base, args):
    scan_file, names = read_scan(base)
    brief = base / "brief.md"
    if not brief.exists():
        raise SystemExit(f"Missing {brief}")
    if args.group < 1:
        raise SystemExit("--group must be at least 1.")
    if state_path(base, "log").exists() and any(
            g["status"] != "pending" for g in load(base, "log")["groups"]):
        raise SystemExit("orca.json already has started groups. Delete it to start over.")
    size = -(-len(names) // -(-len(names) // args.group))  # even groups, each <= --group
    groups = []
    for index in range(0, len(names), size):
        n = len(groups) + 1
        groups.append({"n": n, "clips": names[index:index + size], "log": f"log_{n}.json",
                       "status": "pending", "rounds": 0, "dispatch": None, "task": None})
    specs = [dict(brief=brief, scan=scan_file, count=len(g["clips"]), clips=", ".join(g["clips"]),
                  out=out_path(base, g)) for g in groups]
    return groups, specs, f"{len(names)} clips in {len(groups)} groups of up to {size}."


def prepare_one(base, args, kind):
    """The single-worker kinds: one group whose inputs go to review_orca.py."""
    out = KINDS[kind]["out"]
    if kind == "brief":
        scan_file, names = read_scan(base)
        clips = sample_evenly(names, args.sample)
        notes = Path(args.notes).read_text(encoding="utf-8").strip() if args.notes else "chưa có"
        inputs = ["--scan", scan_file, "--clips", ",".join(clips)]
        spec = dict(scan=scan_file, count=len(clips), total=len(names), clips=", ".join(clips),
                    notes=notes)
        summary = f"{len(clips)} of {len(names)} clips sampled for the brief draft."
    elif kind == "frames":
        frames = Path(args.frames_dir or base / "color" / "frames")
        files = images(frames, "*.png")
        scan_file = base / "scan" / "scan.json"
        log = base / "log.json"
        inputs = ["--frames", frames, "--scan", scan_file]
        spec = dict(frames=frames, files=", ".join(f.name for f in files), count=len(files),
                    scan=scan_file, log=log if log.exists() else "không có")
        summary = f"{len(files)} frames to check."
    elif kind == "titles":
        titles = Path(args.titles or base / "titles.json")
        frames = Path(args.frames_dir or base / "titles" / "frames")
        if not titles.exists():
            raise SystemExit(f"Missing {titles}")
        count = len(json.loads(titles.read_text(encoding="utf-8")))
        files = images(frames, "title_*.png", "title_*.jpg")
        inputs = ["--titles", titles, "--frames", frames]
        spec = dict(titles=titles, frames=frames, count=count, files=", ".join(f.name for f in files))
        summary = f"{count} titles, {len(files)} frames."
    elif kind == "music":
        brief = base / "brief.md"
        files = base / "orca" / "music_files"
        files.mkdir(parents=True, exist_ok=True)
        notes = Path(args.notes).read_text(encoding="utf-8").strip() if args.notes else "chưa có"
        inputs = ["--files", files]
        spec = dict(brief=brief, files=files, notes=notes, length=args.length)
        summary = f"Music search, downloads go to {files}."
    else:  # qc
        frames = Path(args.frames_dir or base / "qc")
        files = images(frames, "*.jpg", "*.png")
        titles = base / "titles.json"
        inputs = ["--frames", frames] + (["--titles", titles] if titles.exists() else [])
        spec = dict(frames=frames, files=", ".join(f.name for f in files), count=len(files),
                    brief=base / "brief.md", titles=titles if titles.exists() else "không có")
        summary = f"{len(files)} QC frames."
    if state_path(base, kind).exists() and any(
            g["status"] in ACTIVE + ("reported",) for g in load(base, kind)["groups"]):
        raise SystemExit(f"{kind} work is still open. Accept it or fall back first.")
    (base / out).unlink(missing_ok=True)  # never let an old result pass the new check
    g = {"n": 1, "out": out, "inputs": [str(i) for i in inputs], "status": "pending", "rounds": 0,
         "dispatch": None, "task": None}
    return [g], [dict(spec, out=base / out)], summary


def cmd_prepare(base, args):
    kind = args.kind
    groups, specs, summary = prepare_log(base, args) if kind == "log" else prepare_one(base, args, kind)
    template = (SPECS / KINDS[kind]["spec"]).read_text(encoding="utf-8")
    target = folder(base, kind)
    target.mkdir(parents=True, exist_ok=True)
    for g, values in zip(groups, specs):
        spec = template.format(check=check_command(base, kind, g), **values)
        spec += "\nPlacement: this machine (local), the user named it.\n"
        (target / f"spec_{g['n']}.md").write_text(spec, encoding="utf-8")
    save(base, kind, {"agent": AGENT, "model": MODEL, "kind": kind, "run": None, "groups": groups})
    print(f"{summary} Specs: {target}")


# ---------------------------------------------------------------- run

def quota():
    """[(window, used percent)] for Antigravity's Gemini models, or None if unknown."""
    try:
        data = orca("account", "list", local=False, timeout=60)
        limits = data["result"]["rateLimits"]["antigravity"]
    except (SystemExit, KeyError, TypeError, subprocess.TimeoutExpired):
        return None
    buckets = [b for b in limits.get("buckets") or [] if b.get("group") == "Gemini Models"]
    if buckets:
        return [(b.get("name") or b.get("id"), b.get("usedPercent")) for b in buckets]
    return [(name, (limits.get(name) or {}).get("usedPercent")) for name in ("session", "weekly")
            if limits.get(name)]


def cmd_quota(base, args):
    found = quota()
    if found is None:
        print("Antigravity quota unknown (Orca did not report it).")
        return
    for name, used in found:
        print(f"{name}: {used}% used")


def cmd_start(base, args):
    kind = args.kind
    state = load(base, kind)
    running = sum(g["status"] in ACTIVE for g in state["groups"])
    todo = [g for g in state["groups"] if g["status"] == "pending"][:max(0, args.max - running)]
    if not todo:
        print(f"Nothing to start ({running} running).")
        return
    found = quota()
    if found is None:
        print("WARNING: Antigravity quota unknown, starting anyway.")
    else:
        high = [f"{name} {used}%" for name, used in found
                if isinstance(used, (int, float)) and used >= QUOTA_LIMIT]
        if high and not args.force:
            raise SystemExit(f"Antigravity quota above {QUOTA_LIMIT}%: {', '.join(high)}. "
                             f"Ask the editor: start anyway with --force, or fall back.")
        print("Antigravity quota: " + ", ".join(f"{name} {used}%" for name, used in found))
    target = folder(base, kind)
    procs = []
    for g in todo:
        command = [str(ORCA), "orchestration", "worker-start", "--environment", "local",
                   "--spec-file", str(target / f"spec_{g['n']}.md"),
                   "--task-title", f"{KINDS[kind]['title'].format(n=g['n'])} ({base.name})",
                   "--worktree", "current", "--agent", AGENT, "--model", MODEL, "--json"]
        if state["run"]:
            command += ["--run", state["run"]]
        out = open(target / f"start_{g['n']}.out", "w", encoding="utf-8")
        err = open(target / f"start_{g['n']}.err", "w", encoding="utf-8")
        procs.append((g, subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=err),
                      out, err))
        if not state["run"]:
            # The first start creates the Run; the others must join it, so wait for it.
            procs[-1][1].wait()
            out.flush()
            receipt = read_receipt(target / f"start_{g['n']}.out")
            state["run"] = (receipt or {}).get("runId")
    for g, proc, out, err in procs:
        proc.wait()
        out.close()
        err.close()
        receipt = read_receipt(target / f"start_{g['n']}.out")
        g["starts"] = g.get("starts", 0) + 1
        if receipt and receipt.get("dispatchId"):
            g.update(status="running", dispatch=receipt["dispatchId"], task=receipt.get("taskId"))
            state["run"] = state["run"] or receipt.get("runId")
            print(f"{kind} {g['n']}: started {g['dispatch']}")
        else:
            g["status"] = "unknown"
            print(f"{kind} {g['n']}: start failed or unknown, see {target / f'start_{g['n']}.err'}. "
                  f"Check `orca orchestration worker-list`, then `orca.py --kind {kind} retry {g['n']}`.")
    save(base, kind, state)


def read_receipt(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    return data.get("result") if data.get("ok") else None


def find(obj, key):
    """First value of key anywhere in a nested JSON object."""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        obj = list(obj.values())
    if isinstance(obj, list):
        for item in obj:
            found = find(item, key)
            if found is not None:
                return found
    return None


def messages(data):
    result = data.get("result") or {}
    for key in ("messages", "rows", "items"):
        if isinstance(result.get(key), list):
            return result[key]
    delivery = result.get("delivery") or {}
    return delivery.get("messages") or []


def cmd_wait(base, args):
    kind = args.kind
    run = load(base, kind)["run"]
    if not run:
        raise SystemExit(f"No Run yet. Run: orca.py --kind {kind} start")
    data = orca("orchestration", "check", "--run", run, "--wait",
                "--types", "worker_done,escalation,question",
                "--timeout-ms", str(args.minutes * 60000), timeout=args.minutes * 60 + 60)
    rows = messages(data)
    if not rows:
        print(f"No report within {args.minutes} minutes.")
        return
    # Other commands may have changed the state during the wait: read it again.
    state = load(base, kind)
    # Each critique round gets a new task and dispatch from Orca, but the same worker
    # terminal, so match on the dispatch first and on the sender after that.
    by_dispatch = {g["dispatch"]: g for g in state["groups"] if g["dispatch"]}
    by_worker = {g["worker"]: g for g in state["groups"] if g.get("worker")}
    for row in rows:
        what = row.get("type") or find(row, "type")
        dispatch = find(row, "dispatchId") or find(row, "fromDispatch")
        sender = row.get("from")
        g = by_dispatch.get(dispatch) or by_worker.get(sender)
        if g:
            g["worker"] = sender or g.get("worker")
            g["dispatch"] = dispatch or g["dispatch"]
            g["task"] = find(row, "taskId") or g.get("task")
        body = str(row.get("body") or find(row, "body") or "").strip()
        label = f"{kind} {g['n']}" if g else f"dispatch {dispatch}"
        print(f"== {label}: {what} (message {row.get('id') or find(row, 'messageId')})")
        print(body[:1500])
        if not g or g["status"] not in ACTIVE:
            continue
        if what == "worker_done":
            g["status"] = "reported"
        elif what == "escalation":
            g["status"] = "escalated"
            print(f"{kind} {g['n']} escalated: answer with `orca.py --kind {kind} reply {g['n']} <file>`, "
                  f"or `orca.py --kind {kind} fallback {g['n']}`.")
        elif what == "question":
            g["status"] = "asked"
            print(f"Answer with: orca.py --kind {kind} reply {g['n']} <file>")
    save(base, kind, state)


def cmd_review(base, args):
    kind = args.kind
    state = load(base, kind)
    g = group(state, args.n)
    issues = folder(base, kind) / f"issues_{g['n']}_r{g['rounds'] + 1}.md"
    issues.parent.mkdir(parents=True, exist_ok=True)
    extra = ["--out", str(issues)] + (["--sample", "5"] if kind == "log" else [])
    out = run_check(base, kind, g, *extra)
    print("\n".join(part for part in (out.stdout.strip(), out.stderr.strip()) if part))
    print(f"Round {g['rounds']} of {MAX_ROUNDS} used. "
          + (f"Machine issues written to {issues}" if out.returncode else "No machine issues."))
    lines = [line[2:] for line in issues.read_text(encoding="utf-8").splitlines()
             if line.startswith("- ")] if issues.exists() else []
    record(base, kind, g, "review", machine=dict(Counter(categorize(line) for line in lines)))
    if out.returncode:
        raise SystemExit(out.returncode)


def cmd_send(base, args):
    kind = args.kind
    state = load(base, kind)
    g = group(state, args.n)
    require(g, "reported")
    if g["rounds"] >= MAX_ROUNDS:
        raise SystemExit(f"{kind} {g['n']} already had {MAX_ROUNDS} rounds. Fix it yourself, "
                         f"then: orca.py --kind {kind} accept {g['n']} --by claude")
    body = Path(args.critique).read_text(encoding="utf-8").strip()
    body += (f"\n\nĐây là vòng sửa {g['rounds'] + 1}/{MAX_ROUNDS}. Sửa trực tiếp {out_path(base, g)}, "
             f"chạy lại lệnh tự kiểm:\n{check_command(base, kind, g)}\nrồi báo lại bằng worker_done.")
    sent = folder(base, kind) / f"critique_{g['n']}_r{g['rounds'] + 1}.md"
    sent.write_text(body, encoding="utf-8")
    result = orca("orchestration", "send", "--to", f"dispatch:{g['dispatch']}",
                  "--subject", f"Phản biện vòng {g['rounds'] + 1}", "--body-file", str(sent))
    if not result.get("ok"):
        raise SystemExit(f"Send failed: {result}")
    g["rounds"] += 1
    g["status"] = "revising"
    save(base, kind, state)
    tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]
    record(base, kind, g, "critique", claude=tags)
    print(f"{kind} {g['n']}: critique round {g['rounds']} sent ({sent})")


def cmd_reply(base, args):
    kind = args.kind
    state = load(base, kind)
    g = group(state, args.n)
    require(g, "asked", "escalated")
    sent = folder(base, kind) / f"reply_{g['n']}_{g.get('replies', 0) + 1}.md"
    sent.write_text(Path(args.answer).read_text(encoding="utf-8").strip(), encoding="utf-8")
    result = orca("orchestration", "send", "--to", f"dispatch:{g['dispatch']}",
                  "--subject", "Trả lời", "--body-file", str(sent))
    if not result.get("ok"):
        raise SystemExit(f"Send failed: {result}")
    g["replies"] = g.get("replies", 0) + 1
    g["status"] = "revising" if g["rounds"] else "running"
    save(base, kind, state)
    record(base, kind, g, "reply")
    print(f"{kind} {g['n']}: answer sent ({sent}). Run wait again.")


def cmd_retry(base, args):
    kind = args.kind
    state = load(base, kind)
    g = group(state, args.n)
    require(g, "unknown", "escalated")
    if g.get("starts", 0) >= MAX_STARTS:
        raise SystemExit(f"{kind} {g['n']} already started {g['starts']} times. "
                         f"Use: orca.py --kind {kind} fallback {g['n']}")
    g.update(status="pending", dispatch=None, task=None, worker=None)
    save(base, kind, state)
    record(base, kind, g, "retry")
    print(f"{kind} {g['n']}: back to pending. Run: orca.py --kind {kind} start")


def cmd_fallback(base, args):
    kind = args.kind
    state = load(base, kind)
    g = group(state, args.n)
    if g["status"] == "accepted":
        raise SystemExit(f"{kind} {g['n']} is already accepted.")
    g["status"] = "fallback"
    save(base, kind, state)
    record(base, kind, g, "fallback")
    if kind == "log":
        out = base / "scan" / f"selects_{g['n']}.json"
        print(f"group {g['n']}: handed to footage-scout. Give it brief {base / 'brief.md'}, "
              f"scan {base / 'scan' / 'scan.json'}, clips {', '.join(g['clips'])}, result file {out}. "
              f"Then: orca.py accept {g['n']} --by footage-scout")
    else:
        print(f"{kind}: Claude does it. Follow {folder(base, kind) / f'spec_{g['n']}.md'}, write "
              f"{out_path(base, g)}, then: orca.py --kind {kind} accept {g['n']} --by claude")


def cmd_accept(base, args):
    kind = args.kind
    state = load(base, kind)
    g = group(state, args.n)
    if args.by == "footage-scout":
        if kind != "log":
            raise SystemExit("footage-scout only takes the shot log.")
        require(g, "fallback")
        result = base / "scan" / f"selects_{g['n']}.json"
        try:
            rows = json.loads(result.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError) as error:
            raise SystemExit(f"Cannot read {result}: {error}")
        if not isinstance(rows, list):
            raise SystemExit(f"{result} must be a JSON array.")
    else:
        allowed = ("reported", "revising", "asked", "escalated")
        require(g, *(allowed + ("fallback",) if args.by == "claude" else allowed))
        check = run_check(base, kind, g)
        if check.returncode:
            raise SystemExit(f"{out_path(base, g).name} does not pass the check yet:\n"
                             + (check.stdout.strip() or check.stderr.strip()))
    g["status"] = "accepted"
    g["fixed_by"] = args.by
    save(base, kind, state)
    record(base, kind, g, "accept", by=args.by)
    print(f"{kind} {g['n']}: accepted ({args.by}, {g['rounds']} rounds)")


def cmd_merge(base, args):
    state = load(base, "log")
    open_groups = [g["n"] for g in state["groups"] if g["status"] != "accepted"]
    if open_groups:
        raise SystemExit(f"Groups not accepted yet: {open_groups}")
    footage_file = base / "footage.json"
    footage = json.loads(footage_file.read_text(encoding="utf-8")) if footage_file.exists() else []
    clip_ids = {Path(c.get("path", "")).stem: c.get("clip_id") for c in footage}
    clip_ids.update({c.get("name"): c.get("clip_id") for c in footage if c.get("name")})
    log, selects = [], []
    for g in state["groups"]:
        if g.get("fixed_by") == "footage-scout":
            rows = json.loads((base / "scan" / f"selects_{g['n']}.json").read_text(encoding="utf-8"))
            for row in rows:
                selects.append({"clip_id": clip_ids.get(row.get("name")), "name": row.get("name"),
                                "in_seconds": row.get("in_seconds"), "out_seconds": row.get("out_seconds"),
                                "score": row.get("score", 0), "tag": row.get("tag", ""),
                                "reason": row.get("reason", ""), "shot_size": None, "angle": None,
                                "log_by": "footage-scout"})
            continue
        entries = json.loads(out_path(base, g).read_text(encoding="utf-8"))
        for entry in entries:
            entry["clip_id"] = clip_ids.get(entry["name"])
            entry["log_by"] = "claude" if g.get("fixed_by") == "claude" else "orca"
            log.append(entry)
            for seg in entry.get("segments", []):
                selects.append({"clip_id": entry["clip_id"], "name": entry["name"],
                                "in_seconds": seg["in_seconds"], "out_seconds": seg["out_seconds"],
                                "score": seg["score"], "tag": seg["tag"], "reason": seg["reason"],
                                "shot_size": seg.get("shot_size", entry.get("shot_size")),
                                "angle": seg.get("angle", entry.get("angle")),
                                "log_by": entry["log_by"]})
    selects.sort(key=lambda s: -s["score"] if isinstance(s["score"], (int, float)) else 0)
    write_json(base / "log.json", log)
    write_json(base / "selects.json", selects)
    missing = sum(1 for s in selects if s["clip_id"] is None)
    print(f"log.json: {len(log)} clips. selects.json: {len(selects)} segments"
          + (f", {missing} without clip_id" if missing else ""))


# ---------------------------------------------------------------- overview

def present_kinds(base):
    return [k for k in KINDS if state_path(base, k).exists()]


def cmd_status(base, args):
    kinds = present_kinds(base)
    if not kinds:
        print("No Orca work in this project.")
    for kind in kinds:
        state = load(base, kind)
        print(f"{kind}: run {state['run']}, {state['agent']} {state['model']}")
        for g in state["groups"]:
            extra = f", fixed by {g['fixed_by']}" if g.get("fixed_by") else ""
            size = f", {len(g['clips'])} clips" if "clips" in g else ""
            print(f"  {g['n']}: {g['status']}{size}, round {g['rounds']}/{MAX_ROUNDS}, "
                  f"{g['dispatch']}{extra}")


def cmd_stats(base, args):
    path = base / "orca_stats.json"
    events = json.loads(path.read_text(encoding="utf-8"))["events"] if path.exists() else []
    if not events and not present_kinds(base):
        print("No Orca stats in this project.")
        return
    for kind in present_kinds(base):
        groups = load(base, kind)["groups"]
        mine = [e for e in events if e["kind"] == kind]
        by = Counter(g.get("fixed_by") or g["status"] for g in groups)
        rounds = Counter(g["rounds"] for g in groups if g["status"] == "accepted")
        machine = Counter()
        for e in mine:
            if e["event"] == "review":
                machine.update(e.get("machine") or {})
        claude = Counter(t for e in mine if e["event"] == "critique" for t in e.get("claude") or [])
        print(f"{kind}: {len(groups)} groups, " + ", ".join(f"{k} {v}" for k, v in by.items()))
        print("  accepted: " + (", ".join(f"{c} after {r} round(s)" for r, c in sorted(rounds.items()))
                                             or "none yet"))
        print("  machine issues: " + (", ".join(f"{k} {v}" for k, v in machine.most_common()) or "none"))
        print("  Claude's critique: " + (", ".join(f"{k} {v}" for k, v in claude.most_common()) or "none"))
        fallbacks = sum(e["event"] == "fallback" for e in mine)
        retries = sum(e["event"] == "retry" for e in mine)
        if fallbacks or retries:
            print(f"  retries {retries}, fallbacks {fallbacks}")


def cmd_cleanup(base, args):
    """Stop or release every worker this project still holds open in Orca."""
    runs = {load(base, k)["run"] for k in present_kinds(base)} - {None}
    if not runs:
        print("No Orca runs in this project.")
        return
    for run in sorted(runs):
        data = orca("orchestration", "worker-list", "--run", run)
        workers = (data.get("result") or {}).get("workers") or []
        for w in workers:
            dispatch, terminal = w.get("dispatchId"), w.get("terminalState")
            if not dispatch or terminal in ("released", None):
                continue
            live = w.get("liveness") not in ("exited", None) and w.get("state") not in ("succeeded", "failed")
            action = "worker-stop" if live else "worker-release"
            result = orca("orchestration", action, "--dispatch", dispatch)
            print(f"{run} {dispatch}: {action} -> {'ok' if result.get('ok') else result}")
        print(f"{run}: {len(workers)} workers checked")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir")
    parser.add_argument("--kind", choices=list(KINDS), default="log")
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("--group", type=int, default=25)
    prepare.add_argument("--sample", type=int, default=40)
    prepare.add_argument("--notes")
    prepare.add_argument("--frames-dir")
    prepare.add_argument("--titles")
    prepare.add_argument("--length", default="15-20", help="music: target video length in seconds")
    start = sub.add_parser("start")
    start.add_argument("--max", type=int, default=3)
    start.add_argument("--force", action="store_true")
    sub.add_parser("wait").add_argument("--minutes", type=int, default=30)
    sub.add_parser("review").add_argument("n", type=int)
    send = sub.add_parser("send")
    send.add_argument("n", type=int)
    send.add_argument("critique")
    send.add_argument("--tags", help="comma-separated problem types found by eye")
    accept = sub.add_parser("accept")
    accept.add_argument("n", type=int)
    accept.add_argument("--by", choices=["orca", "claude", "footage-scout"], default="orca")
    reply = sub.add_parser("reply")
    reply.add_argument("n", type=int)
    reply.add_argument("answer")
    sub.add_parser("retry").add_argument("n", type=int)
    sub.add_parser("fallback").add_argument("n", type=int)
    for name in ("merge", "status", "stats", "cleanup", "quota"):
        sub.add_parser(name)
    args = parser.parse_args()
    base = project_dir(args.dir)
    globals()[f"cmd_{args.command}"](base, args)


if __name__ == "__main__":
    main()
