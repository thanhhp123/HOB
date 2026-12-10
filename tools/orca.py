"""Hand the shot log of stage 3 to Orca workers, then review their work.

  orca.py [--dir D] prepare [--group 25]   split scan/scan.json into groups and write specs
  orca.py [--dir D] start [--max 3]        start pending groups as Orca workers, in parallel
  orca.py [--dir D] wait [--minutes 30]    block until a worker reports; record it
  orca.py [--dir D] review <n>             machine-check scan/log_<n>.json, list clips to eyeball
  orca.py [--dir D] send <n> <critique.md> send a critique; refused after 2 rounds
  orca.py [--dir D] reply <n> <answer.md>  answer a worker's question
  orca.py [--dir D] retry <n>              put a failed or escalated group back to pending (2 starts max)
  orca.py [--dir D] fallback <n>           hand a group to the footage-scout subagent
  orca.py [--dir D] accept <n> [--by claude|footage-scout]  close a group once its result checks out
  orca.py [--dir D] merge                  build selects.json and log.json from accepted logs
  orca.py [--dir D] status

D defaults to duAn/<current project>. State lives in D/scan/orca.json so the work
survives /clear. Workers run Antigravity with gemini-4-neon-high on this machine.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from common import PROJECTS, ROOT, write_json

ORCA = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "orca" / "resources" / "bin" / "orca.exe"
AGENT, MODEL = "antigravity", "gemini-4-neon-high"
MAX_ROUNDS = 2
MAX_STARTS = 2
ACTIVE = ("running", "revising", "asked")
SPEC = ROOT / ".claude" / "skills" / "edit" / "orca" / "log-spec.md"
PY = Path(sys.executable)


def project_dir(arg):
    if arg:
        return Path(arg).resolve()
    sys.path.insert(0, str(ROOT / "tools"))
    from state import current_project
    return PROJECTS / current_project()


def load(base):
    path = base / "scan" / "orca.json"
    if not path.exists():
        raise SystemExit(f"No {path}. Run: orca.py prepare")
    return json.loads(path.read_text(encoding="utf-8"))


def save(base, state):
    write_json(base / "scan" / "orca.json", state)


def group(state, number):
    for g in state["groups"]:
        if g["n"] == number:
            return g
    raise SystemExit(f"No group {number}")


def require(g, *statuses):
    if g["status"] not in statuses:
        raise SystemExit(f"Group {g['n']} is {g['status']}, needs {' or '.join(statuses)}.")


def ps_quote(text):
    return "'" + text.replace("'", "''") + "'"


def orca(*args, timeout=None):
    if not ORCA.exists():
        raise SystemExit(f"Orca CLI not found at {ORCA}")
    out = subprocess.run([str(ORCA), *args, "--environment", "local", "--json"],
                         stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=timeout)
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"orca {args[0]} {args[1]} failed ({out.returncode}): "
                         f"{(out.stdout or out.stderr).strip()[:500]}")


def check_command(base, g):
    scan = base / "scan"
    return (f'& "{PY}" "{ROOT / "tools" / "review_log.py"}" "{scan / g["log"]}" '
            f'--scan "{scan / "scan.json"}" --clips {ps_quote(",".join(g["clips"]))}')


def run_check(base, g, *extra):
    return subprocess.run([str(PY), str(ROOT / "tools" / "review_log.py"), str(base / "scan" / g["log"]),
                           "--scan", str(base / "scan" / "scan.json"), "--clips", ",".join(g["clips"]),
                           *extra], capture_output=True, text=True, encoding="utf-8", errors="replace")


def cmd_prepare(base, args):
    scan_file = base / "scan" / "scan.json"
    brief = base / "brief.md"
    for path in (scan_file, brief):
        if not path.exists():
            raise SystemExit(f"Missing {path}")
    names = [c["name"] for c in json.loads(scan_file.read_text(encoding="utf-8"))]
    if not names:
        raise SystemExit(f"{scan_file} has no clips.")
    if args.group < 1:
        raise SystemExit("--group must be at least 1.")
    commas = [n for n in names if "," in n]
    if commas:
        raise SystemExit(f"Clip names with a comma are not supported: {', '.join(commas)}")
    old = base / "scan" / "orca.json"
    if old.exists() and any(g["status"] != "pending" for g in load(base)["groups"]):
        raise SystemExit("orca.json already has started groups. Delete it to start over.")
    size = -(-len(names) // -(-len(names) // args.group))  # even groups, each <= --group
    template = SPEC.read_text(encoding="utf-8")
    folder = base / "scan" / "orca"
    folder.mkdir(parents=True, exist_ok=True)
    groups = []
    for index in range(0, len(names), size):
        g = {"n": len(groups) + 1, "clips": names[index:index + size],
             "log": f"log_{len(groups) + 1}.json", "status": "pending", "rounds": 0,
             "dispatch": None, "task": None}
        spec = template.format(
            brief=brief, scan=scan_file, count=len(g["clips"]), clips=", ".join(g["clips"]),
            out=base / "scan" / g["log"], check=check_command(base, g))
        spec += "\nPlacement: this machine (local), the user named it.\n"
        (folder / f"spec_{g['n']}.md").write_text(spec, encoding="utf-8")
        groups.append(g)
    save(base, {"agent": AGENT, "model": MODEL, "run": None, "groups": groups})
    print(f"{len(names)} clips in {len(groups)} groups of up to {size}. Specs: {folder}")


def cmd_start(base, args):
    state = load(base)
    running = sum(g["status"] in ACTIVE for g in state["groups"])
    todo = [g for g in state["groups"] if g["status"] == "pending"][:max(0, args.max - running)]
    if not todo:
        print(f"Nothing to start ({running} running).")
        return
    folder = base / "scan" / "orca"
    procs = []
    for g in todo:
        command = [str(ORCA), "orchestration", "worker-start", "--environment", "local",
                   "--spec-file", str(folder / f"spec_{g['n']}.md"),
                   "--task-title", f"Log cảnh nhóm {g['n']} ({base.name})",
                   "--worktree", "current", "--agent", AGENT, "--model", MODEL, "--json"]
        if state["run"]:
            command += ["--run", state["run"]]
        out = open(folder / f"start_{g['n']}.out", "w", encoding="utf-8")
        err = open(folder / f"start_{g['n']}.err", "w", encoding="utf-8")
        procs.append((g, subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=err),
                      out, err))
        if not state["run"]:
            # The first start creates the Run; the others must join it, so wait for it.
            procs[-1][1].wait()
            out.flush()
            receipt = read_receipt(folder / f"start_{g['n']}.out")
            state["run"] = (receipt or {}).get("runId")
    for g, proc, out, err in procs:
        proc.wait()
        out.close()
        err.close()
        receipt = read_receipt(folder / f"start_{g['n']}.out")
        g["starts"] = g.get("starts", 0) + 1
        if receipt and receipt.get("dispatchId"):
            g.update(status="running", dispatch=receipt["dispatchId"], task=receipt.get("taskId"))
            state["run"] = state["run"] or receipt.get("runId")
            print(f"group {g['n']}: started {g['dispatch']} ({len(g['clips'])} clips)")
        else:
            g["status"] = "unknown"
            print(f"group {g['n']}: start failed or unknown, see {folder / f'start_{g['n']}.err'}. "
                  f"Check `orca orchestration worker-list`, then `orca.py retry {g['n']}`.")
    save(base, state)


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
    run = load(base)["run"]
    if not run:
        raise SystemExit("No Run yet. Run: orca.py start")
    data = orca("orchestration", "check", "--run", run, "--wait",
                "--types", "worker_done,escalation,question",
                "--timeout-ms", str(args.minutes * 60000), timeout=args.minutes * 60 + 60)
    rows = messages(data)
    if not rows:
        print(f"No report within {args.minutes} minutes.")
        return
    # Other commands may have changed the state during the wait: read it again.
    state = load(base)
    # Each critique round gets a new task and dispatch from Orca, but the same worker
    # terminal, so match on the dispatch first and on the sender after that.
    by_dispatch = {g["dispatch"]: g for g in state["groups"] if g["dispatch"]}
    by_worker = {g["worker"]: g for g in state["groups"] if g.get("worker")}
    for row in rows:
        kind = row.get("type") or find(row, "type")
        dispatch = find(row, "dispatchId") or find(row, "fromDispatch")
        sender = row.get("from")
        g = by_dispatch.get(dispatch) or by_worker.get(sender)
        if g:
            g["worker"] = sender or g.get("worker")
            g["dispatch"] = dispatch or g["dispatch"]
            g["task"] = find(row, "taskId") or g.get("task")
        body = str(row.get("body") or find(row, "body") or "").strip()
        label = f"group {g['n']}" if g else f"dispatch {dispatch}"
        print(f"== {label}: {kind} (message {row.get('id') or find(row, 'messageId')})")
        print(body[:1500])
        if not g or g["status"] not in ACTIVE:
            continue
        if kind == "worker_done":
            g["status"] = "reported"
        elif kind == "escalation":
            g["status"] = "escalated"
            print(f"Group {g['n']} escalated: answer with `orca.py reply {g['n']} <file>`, "
                  f"or `orca.py fallback {g['n']}`.")
        elif kind == "question":
            g["status"] = "asked"
            print(f"Answer with: orca.py reply {g['n']} <file>")
    save(base, state)


def cmd_review(base, args):
    state = load(base)
    g = group(state, args.n)
    issues = base / "scan" / "orca" / f"issues_{g['n']}_r{g['rounds'] + 1}.md"
    issues.parent.mkdir(parents=True, exist_ok=True)
    out = run_check(base, g, "--out", str(issues), "--sample", "5")
    print("\n".join(part for part in (out.stdout.strip(), out.stderr.strip()) if part))
    print(f"Round {g['rounds']} of {MAX_ROUNDS} used. Machine issues written to {issues}")
    if out.returncode:
        raise SystemExit(out.returncode)


def cmd_send(base, args):
    state = load(base)
    g = group(state, args.n)
    require(g, "reported")
    if g["rounds"] >= MAX_ROUNDS:
        raise SystemExit(f"Group {g['n']} already had {MAX_ROUNDS} rounds. Fix it yourself, "
                         f"then: orca.py accept {g['n']} --by claude")
    body = Path(args.critique).read_text(encoding="utf-8").strip()
    body += (f"\n\nĐây là vòng sửa {g['rounds'] + 1}/{MAX_ROUNDS}. Sửa trực tiếp {base / 'scan' / g['log']}, "
             f"chạy lại lệnh tự kiểm:\n{check_command(base, g)}\nrồi báo lại bằng worker_done.")
    sent = base / "scan" / "orca" / f"critique_{g['n']}_r{g['rounds'] + 1}.md"
    sent.write_text(body, encoding="utf-8")
    result = orca("orchestration", "send", "--to", f"dispatch:{g['dispatch']}",
                  "--subject", f"Phản biện vòng {g['rounds'] + 1}", "--body-file", str(sent))
    if not result.get("ok"):
        raise SystemExit(f"Send failed: {result}")
    g["rounds"] += 1
    g["status"] = "revising"
    save(base, state)
    print(f"group {g['n']}: critique round {g['rounds']} sent ({sent})")


def cmd_reply(base, args):
    state = load(base)
    g = group(state, args.n)
    require(g, "asked", "escalated")
    sent = base / "scan" / "orca" / f"reply_{g['n']}_{g.get('replies', 0) + 1}.md"
    sent.write_text(Path(args.answer).read_text(encoding="utf-8").strip(), encoding="utf-8")
    result = orca("orchestration", "send", "--to", f"dispatch:{g['dispatch']}",
                  "--subject", "Trả lời", "--body-file", str(sent))
    if not result.get("ok"):
        raise SystemExit(f"Send failed: {result}")
    g["replies"] = g.get("replies", 0) + 1
    g["status"] = "revising" if g["rounds"] else "running"
    save(base, state)
    print(f"group {g['n']}: answer sent ({sent}). Run wait again.")


def cmd_retry(base, args):
    state = load(base)
    g = group(state, args.n)
    require(g, "unknown", "escalated")
    if g.get("starts", 0) >= MAX_STARTS:
        raise SystemExit(f"Group {g['n']} already started {g['starts']} times. "
                         f"Use: orca.py fallback {g['n']}")
    g.update(status="pending", dispatch=None, task=None, worker=None)
    save(base, state)
    print(f"group {g['n']}: back to pending. Run: orca.py start")


def cmd_fallback(base, args):
    state = load(base)
    g = group(state, args.n)
    if g["status"] == "accepted":
        raise SystemExit(f"Group {g['n']} is already accepted.")
    g["status"] = "fallback"
    save(base, state)
    out = base / "scan" / f"selects_{g['n']}.json"
    print(f"group {g['n']}: handed to footage-scout. Give it brief {base / 'brief.md'}, "
          f"scan {base / 'scan' / 'scan.json'}, clips {', '.join(g['clips'])}, result file {out}. "
          f"Then: orca.py accept {g['n']} --by footage-scout")


def cmd_accept(base, args):
    state = load(base)
    g = group(state, args.n)
    if args.by == "footage-scout":
        require(g, "fallback")
        result = base / "scan" / f"selects_{g['n']}.json"
        try:
            rows = json.loads(result.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError) as error:
            raise SystemExit(f"Cannot read {result}: {error}")
        if not isinstance(rows, list):
            raise SystemExit(f"{result} must be a JSON array.")
    else:
        require(g, "reported", "revising", "asked", "escalated")
        check = run_check(base, g)
        if check.returncode:
            raise SystemExit(f"{g['log']} does not pass the check yet:\n"
                             + (check.stdout.strip() or check.stderr.strip()))
    g["status"] = "accepted"
    g["fixed_by"] = args.by
    save(base, state)
    print(f"group {g['n']}: accepted ({args.by}, {g['rounds']} rounds)")


def cmd_merge(base, args):
    state = load(base)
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
        entries = json.loads((base / "scan" / g["log"]).read_text(encoding="utf-8"))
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


def cmd_status(base, args):
    state = load(base)
    print(f"Run {state['run']}, {state['agent']} {state['model']}")
    for g in state["groups"]:
        extra = f", fixed by {g['fixed_by']}" if g.get("fixed_by") else ""
        print(f"  group {g['n']}: {g['status']}, {len(g['clips'])} clips, "
              f"round {g['rounds']}/{MAX_ROUNDS}, {g['dispatch']}{extra}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare").add_argument("--group", type=int, default=25)
    sub.add_parser("start").add_argument("--max", type=int, default=3)
    sub.add_parser("wait").add_argument("--minutes", type=int, default=30)
    sub.add_parser("review").add_argument("n", type=int)
    send = sub.add_parser("send")
    send.add_argument("n", type=int)
    send.add_argument("critique")
    accept = sub.add_parser("accept")
    accept.add_argument("n", type=int)
    accept.add_argument("--by", choices=["orca", "claude", "footage-scout"], default="orca")
    reply = sub.add_parser("reply")
    reply.add_argument("n", type=int)
    reply.add_argument("answer")
    sub.add_parser("retry").add_argument("n", type=int)
    sub.add_parser("fallback").add_argument("n", type=int)
    sub.add_parser("merge")
    sub.add_parser("status")
    args = parser.parse_args()
    base = project_dir(args.dir)
    globals()[f"cmd_{args.command}"](base, args)


if __name__ == "__main__":
    main()
