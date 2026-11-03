"""Hook: restore project state after a restart, /clear or /compact, and remind the editor
to run them. Hooks cannot run /clear or /compact themselves.

  context_guard.py session   SessionStart: print the project state.
  context_guard.py prompt    UserPromptSubmit: tell Claude the context is heavy.
  context_guard.py stop      Stop: count the turn's tokens (tools/tokens.py) and show the
                             editor a reminder at the end of a turn.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
LIMIT_TOKENS = 120_000
CLEAR_TOKENS = 40_000
TAIL_BYTES = 2_000_000


def last_context_tokens(transcript):
    path = Path(transcript)
    if not path.is_file():
        return 0
    with path.open("rb") as file:
        file.seek(max(path.stat().st_size - TAIL_BYTES, 0))
        lines = file.read().decode("utf-8", "replace").splitlines()
    for line in reversed(lines):
        if '"usage"' not in line:
            continue
        try:
            usage = json.loads(line).get("message", {}).get("usage")
        except ValueError:
            continue
        if usage:
            return (usage.get("input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
                    + usage.get("cache_creation_input_tokens", 0))
    return 0


def usage_line(transcript):
    """Count this turn's API calls into duAn/<project>/tokens.json. A failure here must not
    break the hook's other reminders."""
    import state
    import tokens
    try:
        return tokens.record(transcript, state.load()) if Path(transcript).is_file() else None
    except SystemExit:
        return None
    except Exception as error:  # noqa: BLE001
        return f"Không đo được token: {error}"


def stage_just_finished():
    """True once after each stage succeeds."""
    import state
    try:
        project = state.load()
    except SystemExit:
        return False
    if not project.pop("remind_clear", False):
        return False
    state.save(project)
    return True


def main():
    mode = sys.argv[1]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if mode == "session":
        try:
            import state
            print("Saturn project state:\n" + state.describe(state.load()))
        except SystemExit:
            print("Saturn: no active project. Run /edit to start one.")
        return
    transcript = json.load(sys.stdin).get("transcript_path", "")
    tokens = last_context_tokens(transcript)
    if mode == "prompt" and tokens >= LIMIT_TOKENS:
        print(f"Context is about {tokens // 1000}k tokens. Finish the current step, save progress "
              "with tools/state.py, then tell the editor to run /compact, or /clear and /edit "
              "if the stage has just succeeded.")
    elif mode == "stop":
        messages = [usage_line(transcript)]
        finished = stage_just_finished()
        if finished and tokens >= CLEAR_TOKENS:
            messages.append(f"Xong một bước, context khoảng {tokens // 1000}k: gõ /clear rồi /edit để sang bước sau.")
        elif tokens >= LIMIT_TOKENS:
            messages.append(f"Context khoảng {tokens // 1000}k: gõ /compact, hoặc /clear rồi /edit nếu vừa xong bước.")
        messages = [message for message in messages if message]
        if messages:
            print(json.dumps({"systemMessage": "\n".join(messages)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
