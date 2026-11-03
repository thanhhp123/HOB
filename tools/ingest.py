"""Import footage into the open Resolve project and link 1/8 proxies, batch by batch.

  ingest.py <folder> --project <name> [--fps 30] [--batch-gb 5] [--scale 8]
                     [--resolve-project <name>]

The Resolve API cannot generate proxies, so ffmpeg makes them and LinkProxyMedia attaches
them. Each batch of about --batch-gb of source footage is imported, proxied, linked and
saved before the next one starts. Progress is kept in duAn/<name>/ingest.json after every
clip, so running the same command again resumes, retries failed clips and picks up new
files. Run it in the background. Exit code 1 means some clips need attention.
"""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from common import (PROJECTS, VIDEO_EXT, connect_resolve, media_files, probe, run, tool,
                    unique_names, write_json)

GB = 1024 ** 3
MIN_FREE_GB = 5
FPS_TOLERANCE = 0.01
HARDWARE = ["-c:v", "h264_amf", "-quality", "speed", "-rc", "vbr_peak", "-b:v", "1M", "-maxrate", "2M"]
SOFTWARE = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "26"]


def encoders():
    ffmpeg = tool("ffmpeg")
    trial = run([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
        "color=c=black:s=320x180:d=0.2", "-c:v", "h264_amf", "-f", "null", "-",
    ], timeout=30)
    return [HARDWARE, SOFTWARE] if trial.returncode == 0 else [SOFTWARE]


def split_batches(files, names, limit, first_index=1):
    batches, current, size = [], [], 0
    for path in files:
        bytes_ = path.stat().st_size
        if current and size + bytes_ > limit:
            batches.append(current)
            current, size = [], 0
        current.append({"path": str(path), "name": names[path], "bytes": bytes_, "status": "todo"})
        size += bytes_
    if current:
        batches.append(current)
    return [{"index": first_index + i, "clips": clips} for i, clips in enumerate(batches)]


def load_plan(path, folder, limit):
    plan = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"batches": []}
    known = [Path(c["path"]) for b in plan["batches"] for c in b["clips"]]
    seen = set(known)
    fresh = [p for p in media_files([folder], VIDEO_EXT) if p not in seen]
    names = unique_names(known + fresh)
    plan["batches"] += split_batches(fresh, names, limit, len(plan["batches"]) + 1)
    return plan


def pool_items(pool):
    items, stack = {}, [pool.GetRootFolder()]
    while stack:
        folder = stack.pop()
        stack += folder.GetSubFolderList() or []
        for item in folder.GetClipList() or []:
            path = item.GetClipProperty("File Path")
            if path:
                items[os.path.normcase(path)] = item
    return items


def make_proxy(source, proxy, timecode, scale, options):
    if proxy.exists():
        return None
    partial = proxy.with_suffix(".part.mp4")
    error = "no encoder ran"
    # LinkProxyMedia refuses a proxy whose start timecode differs, drop-frame ";" included.
    stamp = ["-timecode", timecode] if timecode else []
    for video_args in options:
        result = run([
            tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
            "-map", "0:v:0", "-map", "0:a?",
            "-vf", f"scale=trunc(iw/{2 * scale})*2:trunc(ih/{2 * scale})*2,format=yuv420p",
            *video_args, "-c:a", "aac", "-b:a", "128k", "-map_metadata", "0", *stamp,
            "-fps_mode", "passthrough", str(partial),
        ])
        if result.returncode == 0:
            os.replace(partial, proxy)
            return None
        partial.unlink(missing_ok=True)
        error = result.stderr.strip()[-300:]
    return error


def process_clip(clip, item, folder, scale, options):
    """Return an error string, or None once the proxy is linked and readable."""
    source = Path(clip["path"])
    proxy = folder / f"{clip['name']}.mp4"
    if item is None:
        return "import failed"
    try:
        info = probe(source)
    except (SystemExit, subprocess.TimeoutExpired) as error:
        return str(error)[-300:]
    clip["info"] = info
    error = make_proxy(source, proxy, item.GetClipProperty("Start TC"), scale, options)
    if error:
        return error
    try:
        check = probe(proxy)
    except (SystemExit, subprocess.TimeoutExpired) as error:
        proxy.unlink(missing_ok=True)
        return str(error)[-300:]
    if abs(check["duration"] - info["duration"]) >= 0.1 or check["fps"] != info["fps"]:
        proxy.unlink(missing_ok=True)
        return f"proxy mismatch: {check['duration']}s {check['fps']}fps"
    if not item.LinkProxyMedia(str(proxy.resolve())):
        proxy.unlink(missing_ok=True)
        return "LinkProxyMedia returned False"
    if item.GetClipProperty("Proxy") in ("", "None", "Offline", None):
        return "proxy not attached after linking"
    clip["proxy"] = str(proxy)
    clip["proxy_size"] = f"{check['width']}x{check['height']}"
    clip["clip_id"] = item.GetUniqueId()
    return None


def write_footage(folder, plan):
    clips = [c for b in plan["batches"] for c in b["clips"]]
    write_json(folder / "footage.json", [
        {"clip_id": c.get("clip_id"), "name": c["name"], "path": c["path"], "status": c["status"],
         "error": c.get("error"), "proxy": c.get("proxy"), "proxy_size": c.get("proxy_size"),
         **{k: c.get("info", {}).get(k) for k in
            ("duration", "fps", "width", "height", "codec", "color_transfer")}}
        for c in clips
    ])
    return clips


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("--project", required=True)
    parser.add_argument("--resolve-project")
    parser.add_argument("--fps", type=float, default=30.0)
    parser.add_argument("--batch-gb", type=float, default=5.0)
    parser.add_argument("--scale", type=int, default=8)
    args = parser.parse_args()

    folder = PROJECTS / args.project
    if not folder.is_dir():
        raise SystemExit(f"Project folder not found: {folder}")
    manager = connect_resolve().GetProjectManager()
    project = manager.GetCurrentProject()
    expected = args.resolve_project or args.project
    if project is None or project.GetName() != expected:
        raise SystemExit(f"Resolve must have project {expected} open.")
    timeline_fps = float(project.GetSetting("timelineFrameRate"))
    if abs(timeline_fps - args.fps) > FPS_TOLERANCE:
        raise SystemExit(f"Project timeline is {timeline_fps} fps, expected {args.fps}.")

    plan_file = folder / "ingest.json"
    plan = load_plan(plan_file, args.folder, int(args.batch_gb * GB))
    write_json(plan_file, plan)
    total = len(plan["batches"])
    proxy_dir = folder / "proxy"
    proxy_dir.mkdir(exist_ok=True)
    options = encoders()
    pool = project.GetMediaPool()

    for batch in plan["batches"]:
        clips = [c for c in batch["clips"] if c["status"] != "ok"]
        size = sum(c["bytes"] for c in batch["clips"]) / GB
        if not clips:
            print(f"Batch {batch['index']}/{total}: already done")
            continue
        if shutil.disk_usage(folder).free < MIN_FREE_GB * GB:
            raise SystemExit(f"Less than {MIN_FREE_GB} GB free. Rerun after freeing space.")
        print(f"Batch {batch['index']}/{total}: {len(clips)} clips, {size:.2f} GB", flush=True)
        items = pool_items(pool)
        missing = [c["path"] for c in clips if os.path.normcase(c["path"]) not in items]
        if missing:
            pool.ImportMedia(missing)
            items = pool_items(pool)
        for clip in clips:
            error = process_clip(clip, items.get(os.path.normcase(clip["path"])), proxy_dir,
                                 args.scale, options)
            clip["status"] = "bad" if error else "ok"
            clip["error"] = error
            write_json(plan_file, plan)
            write_footage(folder, plan)
            print(f"  {'BAD' if error else 'ok '} {clip['name']}" + (f": {error}" if error else ""),
                  flush=True)
        manager.SaveProject()

    project.SetSetting("perfProxyMediaMode", "1")
    clips = write_footage(folder, plan)
    bad = [c for c in clips if c["status"] != "ok"]
    print(f"{len(clips) - len(bad)}/{len(clips)} clips ok in {total} batches. "
          f"perfProxyMediaMode={project.GetSetting('perfProxyMediaMode')}. {folder / 'footage.json'}")
    if bad:
        raise SystemExit(f"{len(bad)} clips need attention: " + ", ".join(c["name"] for c in bad))


if __name__ == "__main__":
    main()
