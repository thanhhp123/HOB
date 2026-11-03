"""Shared helpers for the Saturn edit tools."""
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "duAn"
EXPORTS = ROOT / "xuat"
MCP_SRC = Path(os.environ["LOCALAPPDATA"]) / "davinci-resolve-mcp" / "src"
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".mxf", ".avi", ".m4v", ".braw", ".r3d"}
AUDIO_EXT = {".wav", ".mp3", ".flac", ".m4a", ".aac", ".aif", ".aiff", ".ogg"}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def tool(name):
    """Find ffmpeg/ffprobe even when this process started before PATH changed."""
    found = shutil.which(name)
    if found:
        return found
    pattern = os.path.join(
        os.environ["LOCALAPPDATA"], "Microsoft", "WinGet", "Packages",
        "Gyan.FFmpeg*", "*", "bin", f"{name}.exe",
    )
    matches = sorted(glob.glob(pattern))
    if matches:
        return matches[-1]
    raise SystemExit(f"{name} not found. Install with: winget install --id=Gyan.FFmpeg -e")


def run(args, timeout=None):
    return subprocess.run(
        args, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
        text=True, encoding="utf-8", errors="replace",
    )


def frame_rate(video):
    """Streams with no fixed rate report r_frame_rate as 0/0."""
    for key in ("r_frame_rate", "avg_frame_rate"):
        num, _, den = video.get(key, "0/1").partition("/")
        if float(num) and float(den or 1):
            return round(float(num) / float(den or 1), 3)
    return 0.0


def probe(path):
    out = run([
        tool("ffprobe"), "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ], timeout=60)
    if out.returncode != 0:
        raise SystemExit(f"ffprobe failed on {path}: {out.stderr.strip()}")
    data = json.loads(out.stdout)
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    info = {
        "path": str(path),
        "duration": round(float(data["format"].get("duration", 0)), 3),
        "has_audio": audio is not None,
    }
    if video:
        info.update({
            "width": video["width"],
            "height": video["height"],
            "fps": frame_rate(video),
            "codec": video["codec_name"],
            "pix_fmt": video.get("pix_fmt"),
            "color_transfer": video.get("color_transfer"),
        })
    return info


def media_files(inputs, extensions):
    files = []
    for item in inputs:
        path = Path(item)
        if path.is_dir():
            files += [p for p in sorted(path.rglob("*")) if p.suffix.lower() in extensions]
        elif path.suffix.lower() in extensions:
            files.append(path)
        else:
            raise SystemExit(f"Not a supported media file or folder: {item}")
    if not files:
        raise SystemExit("No media files found.")
    return files


def unique_names(paths):
    """Name each file by its stem. Camera cards reuse stems, so repeats get a suffix.

    A suffixed name can equal a real file's stem, so every name is checked against
    those already taken. Proxies and contact sheets are stored by name.
    """
    taken, names = set(), {}
    for path in paths:
        name, count = path.stem, 1
        while name.casefold() in taken:
            count += 1
            name = f"{path.stem}_{count}"
        taken.add(name.casefold())
        names[path] = name
    return names


def connect_resolve():
    base = Path(os.environ["PROGRAMDATA"]) / "Blackmagic Design" / "DaVinci Resolve" / "Support" / "Developer" / "Scripting"
    os.environ.setdefault("RESOLVE_SCRIPT_API", str(base))
    os.environ.setdefault("RESOLVE_SCRIPT_LIB", r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll")
    sys.path.insert(0, str(base / "Modules"))
    import DaVinciResolveScript
    resolve = DaVinciResolveScript.scriptapp("Resolve")
    if resolve is None:
        raise SystemExit("Cannot reach Resolve. Open DaVinci Resolve and run again.")
    return resolve


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
