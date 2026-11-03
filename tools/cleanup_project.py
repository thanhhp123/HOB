"""Delete the finished project's folder in duAn, plans included.

  cleanup_project.py          show what would be deleted and what is kept
  cleanup_project.py --yes    delete it

Refuses unless every stage succeeded and the final video exists in xuat/<project>,
which is outside the folder being deleted. --unfinished skips that check.
"""
import argparse
import json
import os
import shutil

import state as project_state
from common import EXPORTS, PROJECTS, connect_resolve
from ingest import pool_items


def unlink_proxies(project_name, folder):
    """Leave no offline proxies behind in Resolve. The source links stay."""
    footage = folder / "footage.json"
    try:
        manager = connect_resolve().GetProjectManager()
    except SystemExit:
        manager = None
    project = manager.GetCurrentProject() if manager else None
    if not footage.exists() or project is None or project.GetName() != project_name:
        print(f"Proxies not unlinked: project {project_name} is not open. They will show as Offline.")
        return
    items = pool_items(project.GetMediaPool())
    count = 0
    for clip in json.loads(footage.read_text(encoding="utf-8")):
        item = items.get(os.path.normcase(clip["path"]))
        if item and clip.get("proxy") and item.UnlinkProxyMedia():
            count += 1
    manager.SaveProject()
    print(f"Unlinked {count} proxies in Resolve.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--unfinished", action="store_true")
    args = parser.parse_args()

    state = project_state.load()
    folder = (PROJECTS / state["project"]).resolve()
    if folder.parent != PROJECTS.resolve():
        raise SystemExit(f"Refusing to delete outside duAn: {folder}")
    finished = state["stage"] > len(project_state.STAGES)
    exports = EXPORTS / state["project"]
    videos = [p for p in exports.glob("*") if p.is_file()] if exports.is_dir() else []
    if not args.unfinished and not (finished and videos):
        raise SystemExit(f"Project not finished, or no final video in {exports}. Nothing deleted.")

    files = [p for p in folder.rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files) / 1024 ** 3
    if not args.yes:
        print(f"Delete: {folder} ({len(files)} files, {size:.2f} GB)")
        print(f"Keep: {len(videos)} files in {exports}, the source footage, the Resolve project")
        return
    unlink_proxies(state["project"], folder)
    shutil.rmtree(folder)
    project_state.CURRENT.unlink(missing_ok=True)
    print(f"Deleted {folder}. Kept {exports}.")


if __name__ == "__main__":
    main()
