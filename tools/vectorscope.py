"""Vectorscope readout of a Rec.709 frame, to choose Split Tone and Color Slice per scene.

Prints luma percentiles with clipped and crushed shares (Level 1, light).
Then, for shadows / midtones / highlights, the average color cast (angle and
strength on the vectorscope, nearest target). Then, for each Color Slice vector,
how much of the colored area sits there, how saturated and how bright it is.
Saves a vectorscope image with the three tonal zones side by side.

Numbers only: which hues to separate, calm or push is the editor's decision.

Usage:
  PY tools/vectorscope.py frame.png [frame2.png ...] [--out dir] [--json out.json] [--brief]

--brief prints one line per frame (light and midtone cast), to match many clips to a hero.

Skin: pixels within SKIN_WINDOW degrees of the skin line (123°), with skin-like chroma and
luma, report their mean hue, its offset from the line (+ toward yellow, - toward red/magenta),
chroma and luma. Without boxes the mask also catches red/orange props and wood, so it is an
estimate. --skin-boxes file.json gives face/skin boxes per frame as fractions of the frame:
  {"C8072.png": [[x, y, w, h], ...]}
and only pixels inside those boxes are measured.
"""
import argparse
import json
from pathlib import Path

import numpy as np

import common  # noqa: F401  (utf-8 stdout)

import cv2

LUMA = np.array([0.2126, 0.7152, 0.0722])
ZONES = [("shadow", 0.0, 0.25), ("mid", 0.25, 0.65), ("highlight", 0.65, 1.01)]
CHROMA_MIN = 0.03  # below this a pixel counts as neutral
SIZE = 400


def cbcr(rgb):
    y = rgb @ LUMA
    return y, (rgb[..., 2] - y) / 1.8556, (rgb[..., 0] - y) / 1.5748


def angle(cb, cr):
    return np.degrees(np.arctan2(cr, cb)) % 360


def target(rgb):
    _, cb, cr = cbcr(np.array(rgb, dtype=float))
    return float(angle(cb, cr)), float(np.hypot(cb, cr))


# Color Slice vectors, placed where each hue lands on the scope. Skin is the I-line.
VECTORS = {name: target(c)[0] for name, c in [
    ("Red", (1, 0, 0)), ("Yellow", (1, 1, 0)), ("Green", (0, 1, 0)),
    ("Cyan", (0, 1, 1)), ("Blue", (0, 0, 1)), ("Magenta", (1, 0, 1))]}
VECTORS["Skin"] = 123.0
SKIN_WINDOW = 30.0
SKIN_CHROMA = (0.02, 0.22)
SKIN_LUMA = (0.12, 0.92)


def nearest(a):
    names = list(VECTORS)
    d = np.abs((np.array([VECTORS[n] for n in names])[:, None] - np.atleast_1d(a) + 180) % 360 - 180)
    return np.array(names)[d.argmin(axis=0)]


def load(path):
    img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if img is None:
        raise SystemExit(f"cannot read {path}")
    scale = 65535.0 if img.dtype == np.uint16 else 255.0
    if img.shape[1] > 960:
        h = round(img.shape[0] * 960 / img.shape[1])
        img = cv2.resize(img, (960, h), interpolation=cv2.INTER_AREA)
    return img[..., 2::-1].astype(np.float64) / scale  # H x W x 3


def skin(img, boxes=None):
    """Skin hue against the skin line. img is H x W x 3 Rec.709."""
    h, w = img.shape[:2]
    if boxes:
        keep = np.zeros((h, w), bool)
        for x, y0, bw, bh in boxes:
            keep[int(y0 * h):int((y0 + bh) * h), int(x * w):int((x + bw) * w)] = True
    else:
        keep = np.ones((h, w), bool)
    y, cb, cr = cbcr(img)
    ch = np.hypot(cb, cr)
    off = (angle(cb, cr) - VECTORS["Skin"] + 180) % 360 - 180
    m = keep & (np.abs(off) <= SKIN_WINDOW) & (ch >= SKIN_CHROMA[0]) & (ch <= SKIN_CHROMA[1])         & (y >= SKIN_LUMA[0]) & (y <= SKIN_LUMA[1])
    n = int(m.sum())
    if n < 200:
        return {"source": "boxes" if boxes else "estimate", "pixels": n}
    a = float(angle(cb[m].mean(), cr[m].mean()))
    o = (a - VECTORS["Skin"] + 180) % 360 - 180
    return {"source": "boxes" if boxes else "estimate", "pixels": n,
            "share": round(n / keep.sum() * 100, 1),
            "angle": round(a, 1), "offset": round(o, 1),
            "toward": "yellow" if o > 0 else "red/magenta",
            "spread": round(float(np.percentile(np.abs(off[m] - o), 75)), 1),
            "chroma": round(float(ch[m].mean()) * 100, 1), "luma": round(float(y[m].mean()), 3)}


def readout(rgb):
    y, cb, cr = cbcr(rgb)
    chroma = np.hypot(cb, cr)
    out = {"zones": {}, "vectors": {}}
    # Level 1 reads light before color: where the tones sit, what clips or crushes.
    p1, p50, p99 = np.percentile(y, [1, 50, 99])
    out["light"] = {"p1": round(float(p1), 3), "p50": round(float(p50), 3), "p99": round(float(p99), 3),
                    "clip": round(float((rgb.max(axis=1) >= 0.99).mean()) * 100, 2),
                    "crush": round(float((y <= 0.02).mean()) * 100, 2)}
    for name, lo, hi in ZONES:
        m = (y >= lo) & (y < hi)
        if m.sum() < 50:
            continue
        mcb, mcr = cb[m].mean(), cr[m].mean()
        a = float(angle(mcb, mcr))
        out["zones"][name] = {
            "share": round(float(m.mean()) * 100, 1),
            "cast_angle": round(a), "cast_strength": round(float(np.hypot(mcb, mcr)) * 100, 2),
            "cast_toward": str(nearest(a)[0]),
        }
    colored = chroma >= CHROMA_MIN
    out["colored_share"] = round(float(colored.mean()) * 100, 1)
    if colored.any():
        hue = nearest(angle(cb[colored], cr[colored]))
        c, yy = chroma[colored], y[colored]
        for name in VECTORS:
            m = hue == name
            if not m.any():
                continue
            out["vectors"][name] = {
                "share": round(float(m.mean()) * 100, 1),
                "chroma_mean": round(float(c[m].mean()) * 100, 1),
                "chroma_p90": round(float(np.percentile(c[m], 90)) * 100, 1),
                "luma_mean": round(float(yy[m].mean()), 3),
            }
    return out


def scope_panel(rgb, title):
    y, cb, cr = cbcr(rgb)
    half = SIZE / 2
    r = half * 0.92 / 0.5  # chroma 0.5 near the edge
    x = np.clip((half + cb * r).astype(int), 0, SIZE - 1)
    v = np.clip((half - cr * r).astype(int), 0, SIZE - 1)
    idx = v * SIZE + x
    count = np.bincount(idx, minlength=SIZE * SIZE).astype(float)
    col = np.stack([np.bincount(idx, rgb[:, k], SIZE * SIZE) for k in range(3)], axis=1)
    col /= np.maximum(count, 1)[:, None]
    col /= np.maximum(col.max(axis=1, keepdims=True), 1e-6)
    bright = np.log1p(count) / max(np.log1p(count).max(), 1e-6)
    img = (col * (0.25 + 0.75 * bright[:, None]) * (count[:, None] > 0)).reshape(SIZE, SIZE, 3)
    img = (img[..., ::-1] * 255).astype(np.uint8)  # to BGR

    c = (int(half), int(half))
    grey = (90, 90, 90)
    cv2.circle(img, c, int(0.5 * r), grey, 1)
    cv2.circle(img, c, int(0.25 * r), grey, 1)
    sk = np.radians(VECTORS["Skin"])
    cv2.line(img, c, (int(half + np.cos(sk) * half), int(half - np.sin(sk) * half)), grey, 1)
    for name, rgb_t in [("R", (1, 0, 0)), ("Yl", (1, 1, 0)), ("G", (0, 1, 0)),
                        ("Cy", (0, 1, 1)), ("B", (0, 0, 1)), ("Mg", (1, 0, 1))]:
        a, s = target(rgb_t)
        px = (int(half + np.cos(np.radians(a)) * s * r * 0.75), int(half - np.sin(np.radians(a)) * s * r * 0.75))
        cv2.rectangle(img, (px[0] - 6, px[1] - 6), (px[0] + 6, px[1] + 6), (160, 160, 160), 1)
        cv2.putText(img, name, (px[0] + 8, px[1] + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
    cv2.putText(img, title, (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (230, 230, 230), 1)
    return img


def skin_line(sk):
    if "angle" not in sk:
        return f"- ({sk['source']}, {sk['pixels']} px)"
    tag = "" if sk["source"] == "boxes" else " est"
    return (f"{sk['angle']}° {sk['offset']:+} {sk['toward']} spread {sk['spread']}, "
            f"chroma {sk['chroma']} luma {sk['luma']}{tag}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames", nargs="+")
    ap.add_argument("--out", help="folder for <frame>_scope.png (default: next to the frame)")
    ap.add_argument("--json", help="write all readouts to this file")
    ap.add_argument("--brief", action="store_true", help="one line per frame")
    ap.add_argument("--skin-boxes", help="json {frame name: [[x, y, w, h] fractions]} to measure skin only there")
    a = ap.parse_args()
    boxes = json.loads(Path(a.skin_boxes).read_text(encoding="utf-8")) if a.skin_boxes else {}

    report = {}
    if a.brief:
        print("frame: luma p1 / p50 / p99, clipped% crushed%, mid cast angle strength x100 toward")
    for f in a.frames:
        f = Path(f)
        img = load(f)
        rgb = img.reshape(-1, 3)
        y = rgb @ LUMA
        res = readout(rgb)
        res["skin"] = skin(img, boxes.get(f.name))
        report[f.name] = res

        panels = [scope_panel(rgb, "all")]
        panels += [scope_panel(rgb[(y >= lo) & (y < hi)], n) for n, lo, hi in ZONES
                   if ((y >= lo) & (y < hi)).sum() > 0]
        out_dir = Path(a.out) if a.out else f.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        img_path = out_dir / f"{f.stem}_scope.png"
        cv2.imwrite(str(img_path), np.concatenate(panels, axis=1))

        lt = res["light"]
        if a.brief:
            z = res["zones"].get("mid")
            cast = f"{z['cast_angle']:3}° {z['cast_strength']:5} {z['cast_toward']}" if z else "-"
            print(f"{f.name}: {lt['p1']} / {lt['p50']} / {lt['p99']}, {lt['clip']}% {lt['crush']}%, {cast}, "
                  f"skin {skin_line(res['skin'])}")
            continue
        print(f"{f.name}  (scope: {img_path})")
        print(f"  luma p1 {lt['p1']}  p50 {lt['p50']}  p99 {lt['p99']}  "
              f"clipped {lt['clip']}%  crushed {lt['crush']}%  (Rec.709 mid gray 0.435)")
        print(f"  skin vs skin line 123°: {skin_line(res['skin'])}")
        print("  cast per zone: share%, angle, strength x100, toward")
        for n, z in res["zones"].items():
            print(f"    {n:9} {z['share']:5}%  {z['cast_angle']:3}°  {z['cast_strength']:5}  {z['cast_toward']}")
        print(f"  colored pixels {res['colored_share']}% (chroma >= {CHROMA_MIN * 100:g})")
        print("  vector: share% of colored, chroma mean / p90 x100, luma mean")
        for n, v in sorted(res["vectors"].items(), key=lambda kv: -kv[1]["share"]):
            print(f"    {n:8} {v['share']:5}%  {v['chroma_mean']:5} / {v['chroma_p90']:5}  {v['luma_mean']}")
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
