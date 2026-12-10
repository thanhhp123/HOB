"""Check what an Orca worker wrote for the brief, frames, titles and qc jobs.

  review_orca.py brief  <out.json> --scan scan.json --clips a,b,c
  review_orca.py frames <out.json> --frames <dir> [--scan scan.json]
  review_orca.py titles <out.json> --titles titles.json --frames <dir>
  review_orca.py qc     <out.json> --frames <dir> [--titles titles.json]
  review_orca.py music  <out.json> --files <download dir>
  add --out issues.md to write the problems as the critique to send back

Problems are mistakes in the worker's file: they are printed one per line, written to
--out, and exit 1. Once the file is right it prints OK, then the findings Claude must look
at by eye: a frame that shows the wrong clip, a misspelled title, a QC frame with an issue.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image

from common import write_json  # noqa: F401  (keeps stdout in UTF-8)

TIME_OF_DAY = {"day", "golden", "blue", "night", "indoor"}
VERDICT = {"yes", "no", "unsure"}
SPELLING = {"ok", "error", "unsure"}
QC_ISSUES = {"black", "flash", "letterbox", "framing", "soft", "artifact", "text_cut",
             "text_spelling", "color_shift", "other"}
LICENSES = {"pixabay", "cc0", "cc-by", "youtube-audio-library", "other"}
AUDIO = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac"}
SAFE = 0.05  # title safe area: 5% in from every edge


def text(value):
    return isinstance(value, str) and value.strip() != ""


def read_array(path, key=None):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, [f"Chưa có file {path}"]
    except json.JSONDecodeError as error:
        return None, [f"{path} không phải JSON hợp lệ: {error}"]
    want = dict if key == "object" else list
    if not isinstance(data, want):
        return None, [f"File phải là JSON {'object' if want is dict else 'array'}"]
    return data, []


def index_rows(rows, key, expected, problems):
    """rows by their key; flags rows that are not objects, unknown, or repeated, and missing keys."""
    found = {}
    for row in rows:
        name = row.get(key) if isinstance(row, dict) else None
        if name not in expected:
            problems.append(f"Mục không được giao hoặc sai tên ({key}): {name!r}")
        elif name in found:
            problems.append(f"{name}: xuất hiện nhiều lần")
        else:
            found[name] = row
    missing = [str(e) for e in expected if e not in found]
    if missing:
        problems.append(f"Thiếu kết quả cho {len(missing)} mục: {', '.join(missing)}")
    return found


def check_brief(args):
    data, problems = read_array(args.out, "object")
    if data is None:
        return problems, []
    clips = set(args.clips.split(","))
    for key in ("summary",):
        if not text(data.get(key)):
            problems.append(f"thiếu {key}")
    for key in ("subjects", "locations", "questions"):
        value = data.get(key)
        if not isinstance(value, list) or not value or not all(text(v) for v in value):
            problems.append(f"{key} phải là mảng chuỗi, không để trống")
    tod = data.get("time_of_day")
    if not isinstance(tod, list) or not tod or not all(isinstance(t, str) and t in TIME_OF_DAY for t in tod):
        problems.append(f"time_of_day phải là mảng, chỉ nhận {'|'.join(sorted(TIME_OF_DAY))}")
    options = data.get("story_options")
    if not isinstance(options, list) or not 2 <= len(options) <= 3:
        problems.append("story_options phải có 2 đến 3 hướng")
        options = options if isinstance(options, list) else []
    for i, option in enumerate(options, 1):
        if not isinstance(option, dict) or not text(option.get("title")) or not text(option.get("outline")):
            problems.append(f"story_options {i}: thiếu title hoặc outline")
            continue
        names = option.get("clips")
        if not isinstance(names, list) or not names:
            problems.append(f"story_options {i}: clips phải là mảng tên clip, không để trống")
        else:
            problems += [f"story_options {i}: clip {n!r} không có trong danh sách được giao"
                         for n in names if n not in clips]
    for key, low in (("standout_clips", 1), ("problem_clips", 0)):
        rows = data.get(key)
        if not isinstance(rows, list) or len(rows) < low:
            problems.append(f"{key} phải là mảng" + (", ít nhất 1 clip" if low else ""))
            continue
        for row in rows:
            if not isinstance(row, dict) or row.get("name") not in clips or not text(row.get("why")):
                problems.append(f"{key}: mỗi mục phải có name thuộc danh sách được giao và why, "
                                f"đang là {row!r}"[:200])
    findings = [f"câu hỏi cho editor: {q}" for q in data.get("questions") or [] if text(q)]
    return problems, findings


def clip_of(frame_name):
    stem = Path(frame_name).stem
    return Path(stem).stem if Path(stem).suffix.lower() in {".mp4", ".mov", ".mxf", ".mkv"} else stem


def check_frames(args):
    rows, problems = read_array(args.out)
    if rows is None:
        return problems, []
    files = [p.name for p in sorted(Path(args.frames).glob("*.png"))]
    scan = {c["name"] for c in json.loads(Path(args.scan).read_text(encoding="utf-8"))} \
        if args.scan and Path(args.scan).exists() else None
    found = index_rows(rows, "frame", files, problems)
    findings = []
    for name, row in found.items():
        if row.get("clip") != clip_of(name):
            problems.append(f"{name}: clip phải là {clip_of(name)!r}, đang là {row.get('clip')!r}")
        if row.get("match") not in VERDICT:
            problems.append(f"{name}: match chỉ nhận {'|'.join(sorted(VERDICT))}")
        if not text(row.get("seen")):
            problems.append(f"{name}: thiếu seen (mô tả ngắn những gì thấy trên frame)")
        if row.get("match") in ("no", "unsure") and not text(row.get("note")):
            problems.append(f"{name}: match là {row.get('match')} nhưng thiếu note")
        if row.get("match") in ("no", "unsure"):
            findings.append(f"{name}: {row['match']}, {row.get('note', '')}")
        if scan is not None and clip_of(name) not in scan:
            findings.append(f"{name}: không có clip {clip_of(name)!r} trong scan.json, xem bằng mắt")
    return problems, findings


def check_titles(args):
    rows, problems = read_array(args.out)
    if rows is None:
        return problems, []
    titles = json.loads(Path(args.titles).read_text(encoding="utf-8"))
    frames = {int(m.group(1)): p for p in Path(args.frames).iterdir()
              if (m := re.fullmatch(r"title_(\d+)\.(png|jpg)", p.name))}
    expected = [i for i in range(1, len(titles) + 1) if i in frames]
    found = index_rows(rows, "title", expected, problems)
    findings = [f"title {i}: chưa có frame title_{i}.png, chưa soát được"
                for i in range(1, len(titles) + 1) if i not in frames]
    for i, row in found.items():
        where = f"title {i}"
        want = titles[i - 1].get("text")
        if row.get("frame") != frames[i].name:
            problems.append(f"{where}: frame phải là {frames[i].name!r}")
        if row.get("expected") != want:
            problems.append(f"{where}: expected phải chép đúng text trong titles.json: {want!r}")
        if not isinstance(row.get("seen"), str):
            problems.append(f"{where}: thiếu seen (chữ đọc được trên frame)")
        if row.get("spelling") not in SPELLING:
            problems.append(f"{where}: spelling chỉ nhận {'|'.join(sorted(SPELLING))}")
        if row.get("legible") not in VERDICT:
            problems.append(f"{where}: legible chỉ nhận {'|'.join(sorted(VERDICT))}")
        if (row.get("spelling") in ("error", "unsure") or row.get("legible") in ("no", "unsure")) \
                and not text(row.get("note")):
            problems.append(f"{where}: có lỗi hoặc chưa chắc nhưng thiếu note")
        width, height = Image.open(frames[i]).size
        box = row.get("bbox")
        if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, int) and not isinstance(v, bool)
                                                                  for v in box)
                and 0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= height):
            problems.append(f"{where}: bbox phải là [x0, y0, x1, y1] số nguyên pixel trong "
                            f"{width}x{height}, đang là {box!r}")
            box = None
        seen = " ".join(str(row.get("seen", "")).split())
        if isinstance(want, str) and seen != " ".join(want.split()):
            findings.append(f"{where}: đọc được {seen!r}, mong đợi {want!r}")
        if row.get("spelling") in ("error", "unsure") or row.get("legible") in ("no", "unsure"):
            findings.append(f"{where}: spelling {row.get('spelling')}, legible {row.get('legible')}: "
                            f"{row.get('note', '')}")
        if box and (box[0] < width * SAFE or box[1] < height * SAFE
                    or box[2] > width * (1 - SAFE) or box[3] > height * (1 - SAFE)):
            findings.append(f"{where}: bbox {box} ra ngoài vùng an toàn {int(SAFE * 100)}% "
                            f"của {width}x{height}")
    return problems, findings


def check_qc(args):
    rows, problems = read_array(args.out)
    if rows is None:
        return problems, []
    files = sorted({p.name for pattern in ("*.jpg", "*.png") for p in Path(args.frames).glob(pattern)})
    found = index_rows(rows, "frame", files, problems)
    findings = []
    for name, row in found.items():
        issues = row.get("issues")
        if not isinstance(issues, list) or not all(isinstance(i, str) and i in QC_ISSUES for i in issues):
            problems.append(f"{name}: issues phải là mảng, chỉ nhận {'|'.join(sorted(QC_ISSUES))}")
            continue
        if not isinstance(row.get("ok"), bool) or row["ok"] == bool(issues):
            problems.append(f"{name}: ok phải là true khi issues rỗng, false khi có issues")
        if issues and not text(row.get("note")):
            problems.append(f"{name}: có issues nhưng thiếu note")
        if issues:
            findings.append(f"{name}: {', '.join(issues)}: {row.get('note', '')}")
    return problems, findings


def check_music(args):
    data, problems = read_array(args.out, "object")
    if data is None:
        return problems, []
    rows = data.get("candidates")
    if not isinstance(rows, list) or not 4 <= len(rows) <= 6:
        return problems + ["candidates phải là mảng 4 đến 6 bài"], []
    files_dir = Path(args.files).resolve()
    findings, urls, downloaded = [], set(), 0
    for i, row in enumerate(rows, 1):
        where = f"bài {i}"
        if not isinstance(row, dict):
            problems.append(f"{where}: phải là object")
            continue
        for key in ("title", "artist", "why", "section_hint"):
            if not text(row.get(key)):
                problems.append(f"{where}: thiếu {key}")
        url = row.get("url")
        if not (isinstance(url, str) and url.startswith(("http://", "https://"))):
            problems.append(f"{where}: url phải là link http(s) tới trang bài nhạc")
        elif url in urls:
            problems.append(f"{where}: url xuất hiện nhiều lần")
        else:
            urls.add(url)
        lic = row.get("license")
        if lic not in LICENSES:
            problems.append(f"{where}: license chỉ nhận {'|'.join(sorted(LICENSES))}")
        if lic in ("cc-by", "other") and not text(row.get("attribution")):
            problems.append(f"{where}: license {lic} cần attribution (dòng ghi công hoặc điều kiện)")
        if lic == "other":
            findings.append(f"{where} {row.get('title')!r}: giấy phép 'other', editor phải tự đọc "
                            f"điều khoản: {row.get('attribution')}")
        if lic == "cc-by":
            findings.append(f"{where} {row.get('title')!r}: CC-BY, cần ghi công: {row.get('attribution')}")
        dur = row.get("duration_s")
        if not isinstance(dur, (int, float)) or isinstance(dur, bool) or dur <= 0:
            problems.append(f"{where}: duration_s phải là số giây dương")
        bpm = row.get("bpm")
        if bpm is not None and (not isinstance(bpm, (int, float)) or isinstance(bpm, bool) or not 40 <= bpm <= 220):
            problems.append(f"{where}: bpm phải là null hoặc số từ 40 đến 220")
        file = row.get("file")
        if file is None:
            findings.append(f"{where} {row.get('title')!r}: chưa tải được, editor tải tay từ {url}")
            continue
        path = Path(file) if isinstance(file, str) else None
        if path is None or not path.is_absolute() or path.resolve().parent != files_dir:
            problems.append(f"{where}: file phải là null hoặc đường dẫn tuyệt đối nằm thẳng trong {files_dir}")
        elif path.suffix.lower() not in AUDIO:
            problems.append(f"{where}: file phải có đuôi {' '.join(sorted(AUDIO))}")
        elif not path.exists() or path.stat().st_size < 100_000:
            problems.append(f"{where}: file {path.name} không có hoặc nhỏ hơn 100 KB")
        else:
            downloaded += 1
    if downloaded < 3:
        findings.append(f"chỉ {downloaded} bài có file tải về, cần ít nhất 3 để đo")
    return problems, findings


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kind", choices=["brief", "frames", "titles", "qc", "music"])
    parser.add_argument("out")
    parser.add_argument("--scan")
    parser.add_argument("--clips")
    parser.add_argument("--frames")
    parser.add_argument("--titles")
    parser.add_argument("--files")
    parser.add_argument("--out", dest="issues", help="write the problems here")
    args = parser.parse_args()
    need = {"brief": ("scan", "clips"), "frames": ("frames",), "titles": ("titles", "frames"),
            "qc": ("frames",), "music": ("files",)}[args.kind]
    missing = [f"--{n}" for n in need if not getattr(args, n)]
    if missing:
        raise SystemExit(f"{args.kind} needs {' '.join(missing)}")
    problems, findings = globals()[f"check_{args.kind}"](args)
    if args.issues:
        Path(args.issues).write_text("\n".join(f"- {p}" for p in problems) + "\n", encoding="utf-8")
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("OK")
    if findings:
        print("Cần Claude xem:")
        print("\n".join(f"  {f}" for f in findings))


if __name__ == "__main__":
    main()
