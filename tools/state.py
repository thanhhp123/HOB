"""Project state: the only memory the workflow needs to survive /compact and /clear.

  state.py init <project> [--title T]    create duAn/<project>/
  state.py show [<project>]              print the current state
  state.py choose <stage> ai|manual      record how a stage will be done
  state.py plan <stage>                  register plans/<stage>-<name>.md for review
  state.py approve <stage>               record that the editor approved the plan
  state.py success <stage> "<summary>"   close a stage and open the next one
  state.py note "<text>"                 keep a decision for later stages

Stages run strictly in order. From stage 3 on, a stage cannot succeed without an
approved plan.
"""
import argparse
import json
import re
from datetime import datetime, timezone

from common import PROJECTS, write_json

CURRENT = PROJECTS / ".current"
STAGES = {
    1: "ingest",
    2: "proxy",
    3: "selects",
    4: "music",
    5: "assemble",
    6: "color",
    7: "typography",
    8: "export",
}
# Stages where the editor picks between a Claude proposal and doing it by hand.
CHOICE_STAGES = {3, 4, 5, 6, 7}
PLAN_STAGES = {3, 4, 5, 6, 7, 8}


def current_project():
    if not CURRENT.exists():
        raise SystemExit("No active project. Run: state.py init <project>")
    return CURRENT.read_text(encoding="utf-8").strip()


def load(project=None):
    project = project or current_project()
    path = PROJECTS / project / "state.json"
    if not path.exists():
        raise SystemExit(f"Project not found: {project}")
    return json.loads(path.read_text(encoding="utf-8"))


def save(state):
    state["updated"] = datetime.now().isoformat(timespec="seconds")
    write_json(PROJECTS / state["project"] / "state.json", state)


def now_utc():
    """Transcript timestamps are UTC, and tokens.py files each API call by these times."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def token_totals(state):
    path = PROJECTS / state["project"] / "tokens.json"
    if not path.exists():
        return {}
    stages = json.loads(path.read_text(encoding="utf-8")).get("stages", {})
    return {int(n): b["input"] + b["cache_write"] + b["cache_read"] for n, b in stages.items()}


def plan_path(state, number):
    return PROJECTS / state["project"] / "plans" / f"{number}-{STAGES[number]}.md"


def next_step(state):
    number = state["stage"]
    if number > len(STAGES):
        return "All stages succeeded. Editor can run /ket-thuc to delete the project folder."
    status = state["stages"][str(number)]["status"]
    if number in PLAN_STAGES and status == "todo":
        action = f"write {plan_path(state, number).relative_to(PROJECTS)}, then state.py plan {number}"
    elif status == "planned":
        action = "waiting for the editor to approve the plan"
    else:
        action = f"do the work, then state.py success {number}"
    return f"Next: stage {number} ({STAGES[number]}): {action}. Run /edit to continue."


def describe(state):
    lines = [f"Project: {state['project']} | title: {state.get('title') or '-'}"]
    tokens = token_totals(state)
    for number, name in STAGES.items():
        stage = state["stages"][str(number)]
        mark = "x" if stage["status"] == "success" else (">" if number == state["stage"] else " ")
        mode = f" [{stage['mode']}]" if stage.get("mode") else ""
        status = f" ({stage['status']})" if stage["status"] != "todo" else ""
        summary = f": {stage['summary']}" if stage.get("summary") else ""
        used = f" [{tokens[number] // 1000}k token]" if number in tokens else ""
        lines.append(f"[{mark}] {number}. {name}{mode}{status}{summary}{used}")
    if state.get("notes"):
        lines.append("Decisions: " + " | ".join(state["notes"][-10:]))
    lines.append(next_step(state))
    return "\n".join(lines)


def current_stage(state, number):
    if number != state["stage"]:
        raise SystemExit(f"Current stage is {state['stage']}, not {number}.")
    return state["stages"][str(number)]


def check_name(name):
    if name.startswith(".") or re.search(r'[\\/:*?"<>|]', name):
        raise SystemExit(f"Invalid project name: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("project")
    init.add_argument("--title", default="")
    sub.add_parser("show").add_argument("project", nargs="?")
    choose = sub.add_parser("choose")
    choose.add_argument("stage", type=int)
    choose.add_argument("mode", choices=["ai", "manual"])
    sub.add_parser("plan").add_argument("stage", type=int)
    sub.add_parser("approve").add_argument("stage", type=int)
    success = sub.add_parser("success")
    success.add_argument("stage", type=int)
    success.add_argument("summary")
    sub.add_parser("note").add_argument("text")
    args = parser.parse_args()

    if args.command == "init":
        check_name(args.project)
        folder = PROJECTS / args.project
        if (folder / "state.json").exists():
            raise SystemExit(f"Project already exists: {args.project}")
        for name in ("proxy", "scan", "audio", "color", "plans"):
            (folder / name).mkdir(parents=True, exist_ok=True)
        state = {
            "project": args.project,
            "title": args.title,
            "stage": 1,
            "stages": {str(n): {"status": "todo"} for n in STAGES},
            "notes": [],
        }
        state["stages"]["1"]["started"] = now_utc()
        save(state)
        CURRENT.write_text(args.project, encoding="utf-8")
        print(describe(state))
        return
    if args.command == "show":
        print(describe(load(args.project)))
        return

    state = load()
    if args.command == "choose":
        if args.stage not in CHOICE_STAGES:
            raise SystemExit(f"Stage {args.stage} has no ai/manual choice.")
        current_stage(state, args.stage)["mode"] = args.mode
    elif args.command == "plan":
        stage = current_stage(state, args.stage)
        if args.stage not in PLAN_STAGES:
            raise SystemExit(f"Stage {args.stage} needs no plan.")
        path = plan_path(state, args.stage)
        if not path.is_file() or not path.read_text(encoding="utf-8").strip():
            raise SystemExit(f"Write the plan first: {path}")
        stage["status"] = "planned"
    elif args.command == "approve":
        stage = current_stage(state, args.stage)
        if stage["status"] != "planned":
            raise SystemExit(f"Stage {args.stage} has no plan waiting for approval.")
        stage["status"] = "approved"
    elif args.command == "success":
        stage = current_stage(state, args.stage)
        if args.stage in PLAN_STAGES and stage["status"] != "approved":
            raise SystemExit(f"Stage {args.stage} has no approved plan (status: {stage['status']}).")
        stage.update(status="success", summary=args.summary, finished=now_utc())
        state["stage"] = args.stage + 1
        if str(state["stage"]) in state["stages"]:
            state["stages"][str(state["stage"])]["started"] = now_utc()
        state["remind_clear"] = True
    elif args.command == "note":
        state["notes"].append(args.text)
    save(state)
    print(describe(state))


if __name__ == "__main__":
    main()
