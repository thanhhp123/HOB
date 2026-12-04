"""Build a 3D .cube look LUT from a color style's params.json.

The LUT expects Rec.709 gamma 2.4 input (after any log -> Rec.709 conversion
and after the per-clip CDL balance) and returns Rec.709 gamma 2.4.
Inside, it works in DaVinci Wide Gamut primaries with DaVinci Intermediate
encoding, the space the source tutorials grade in. Display white lands near
u=0.51 and middle gray near u=0.31 there, so thresholds in params.json are
given in that range, not in the tutorial's scene-referred values.

Usage:
  PY tools/build_look.py <style_dir> [--size 33] [--preview in.png ...] [--preview-dir dir]
  PY tools/build_look.py <style_dir> --apply in.png out.png [--variant soft]
  PY tools/build_look.py <style_dir> --check before.tif rendered.tif [--variant soft]

--check compares a frame Resolve rendered with the LUT against this script
applied to the same frame rendered without it. Mean error under 0.002 means
the LUT sits on the right node and the right color space.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

import common  # noqa: F401  (utf-8 stdout)

import colour

REC709 = colour.RGB_COLOURSPACES["ITU-R BT.709"]
DWG = colour.RGB_COLOURSPACES["DaVinci Wide Gamut"]
TO_DWG = colour.matrix_RGB_to_RGB(REC709, DWG)
TO_709 = colour.matrix_RGB_to_RGB(DWG, REC709)
LUMA = np.array([0.2126, 0.7152, 0.0722])


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def luma(v):
    return v @ LUMA


def to_work(x):
    lin = np.clip(x, 0, 1) ** 2.4 @ TO_DWG.T
    return colour.models.oetf_DaVinciIntermediate(np.maximum(lin, 0))


def from_work(u):
    lin = colour.models.oetf_inverse_DaVinciIntermediate(u) @ TO_709.T
    return np.clip(np.maximum(lin, 0) ** (1 / 2.4), 0, 1)


def rgb_mixer(u, p):
    m = np.array([p["red"], p["green"], p["blue"]], dtype=float)
    m /= m.sum(axis=1, keepdims=True)  # Resolve's Auto Normalize
    out = u @ m.T
    if p.get("preserve_luminance", True):
        out += (luma(u) - luma(out))[..., None]
    # A diagonal mixer s/s/s with Preserve Luminance and no Auto Normalize (a "De-Sat" node)
    # equals saturation s around luma.
    s = p.get("saturation", 1.0)
    if s != 1.0:
        y = luma(out)[..., None]
        out = y + (out - y) * s
    return out


def kelvin_xyz(kelvin, tint):
    # Planckian white plus Duv. Tint -> Duv = -tint/3000 (positive = magenta) is a guess,
    # not read from Resolve.
    uv = colour.temperature.CCT_to_uv(np.array([kelvin, -tint / 3000.0]), method="Ohno 2013")
    return colour.xy_to_XYZ(colour.UCS_uv_to_xy(uv))


def ca_matrix(p):
    """CAT02 from the source to the target illuminant, as a 3x3 on linear DWG."""
    cat = colour.adaptation.matrix_chromatic_adaptation_VonKries(
        kelvin_xyz(p["source_k"], p.get("source_tint", 0.0)),
        kelvin_xyz(p["target_k"], p.get("target_tint", 0.0)), transform="CAT02")
    return DWG.matrix_XYZ_to_RGB @ cat @ DWG.matrix_RGB_to_XYZ


def chromatic_adaptation(u, p):
    # Resolve FX Chromatic Adaptation: target below source warms, above cools.
    lin = colour.models.oetf_inverse_DaVinciIntermediate(u) @ ca_matrix(p).T
    return colour.models.oetf_DaVinciIntermediate(np.maximum(lin, 0))


def toning(u, p):
    # Wheel numbers are the tutorial's; *_scale converts them to offsets here.
    # Log wheels act much weaker than the Primaries Gamma wheel, see params.json.
    y = luma(u)[..., None]
    lo, hi = p["low_range"], p["high_range"]
    w_shadow = 1 - smoothstep(0.0, lo, y)
    w_high = smoothstep(hi - 0.12, hi + 0.08, y)
    w_mid = smoothstep(0.05, 0.3, y)
    off = (np.array(p["shadow"]) * w_shadow * p["log_scale"]
           + np.array(p["highlight"]) * w_high * p["log_scale"]
           + np.array(p.get("midtone", [0, 0, 0])) * w_mid * p["gamma_scale"])
    # Lum Mix 0 in the tutorial: tint without moving brightness.
    off -= luma(off)[..., None]
    return u + off


def lum_vs_sat(u, p):
    y = luma(u)[..., None]
    f = p["shadow_floor"] + (1 - p["shadow_floor"]) * smoothstep(0, p["shadow_end"], y)
    f *= 1 - (1 - p["highlight_floor"]) * smoothstep(p["highlight_start"], 0.52, y)
    return y + (u - y) * f


def soft_clip(u, p):
    y = luma(u)
    knee, top, lift = p["highlight_knee"], 0.514, p["shadow_lift"]
    over = np.maximum(y - knee, 0)
    span = top - knee
    y2 = np.where(y > knee, knee + span * np.tanh(over / span * p.get("highlight_soft", 1.0)), y)
    y2 = y2 + lift * (1 - smoothstep(0, 0.25, y2))
    return u + (y2 - y)[..., None]


STAGES = [("rgb_mixer", rgb_mixer), ("chromatic_adaptation", chromatic_adaptation),
          ("toning", toning), ("lum_vs_sat", lum_vs_sat), ("soft_clip", soft_clip)]


def transform(x, params, only=None):
    u = to_work(x)
    for name, fn in STAGES:
        p = params.get(name)
        if p and p.get("enabled", True) and (only is None or name in only):
            u = fn(u, p)
    out = from_work(u)
    s = params.get("strength", 1.0)
    return x + (out - x) * s


def merge(base, override):
    out = dict(base)
    for k, v in override.items():
        out[k] = merge(out.get(k, {}), v) if isinstance(v, dict) else v
    return out


def variants(params):
    """look.cube is the full style; each entry under "variants" adds look_<name>.cube."""
    base = {k: v for k, v in params.items() if k != "variants"}
    yield "look", base
    for name, override in params.get("variants", {}).items():
        yield f"look_{name}", merge(base, override)


def write_cube(path, params, size, title):
    r = np.linspace(0, 1, size)
    b, g, rr = np.meshgrid(r, r, r, indexing="ij")  # red changes fastest
    grid = np.stack([rr, g, b], axis=-1).reshape(-1, 3)
    out = transform(grid, params)
    lines = [f'TITLE "{title}"', f"LUT_3D_SIZE {size}",
             "DOMAIN_MIN 0.0 0.0 0.0", "DOMAIN_MAX 1.0 1.0 1.0"]
    lines += [f"{c[0]:.6f} {c[1]:.6f} {c[2]:.6f}" for c in out]
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def load_png(path):
    import cv2
    img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if img is None:
        raise SystemExit(f"cannot read {path}")
    scale = 65535.0 if img.dtype == np.uint16 else 255.0
    return img[..., 2::-1].astype(np.float64) / scale


def save_png(path, rgb):
    import cv2
    cv2.imwrite(str(path), (np.clip(rgb, 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("style_dir")
    ap.add_argument("--size", type=int, default=33)
    ap.add_argument("--preview", nargs="*", default=[])
    ap.add_argument("--preview-dir", help="where previews go (default <style>/preview); project frames go to duAn/")
    ap.add_argument("--apply", nargs=2, metavar=("IN", "OUT"))
    ap.add_argument("--check", nargs=2, metavar=("BEFORE", "RENDERED"))
    ap.add_argument("--variant", default="", help="name under variants; empty = look")
    a = ap.parse_args()

    d = Path(a.style_dir)
    params = json.loads((d / "params.json").read_text(encoding="utf-8"))
    stem = f"look_{a.variant}" if a.variant else "look"
    chosen = dict(variants(params)).get(stem)
    if chosen is None:
        raise SystemExit(f"no variant {a.variant!r} in {d / 'params.json'}")
    if a.apply:
        save_png(a.apply[1], transform(load_png(a.apply[0]), chosen))
        print(a.apply[1])
        return
    if a.check:
        x, r = load_png(a.check[0]), load_png(a.check[1])
        if x.shape != r.shape:
            raise SystemExit(f"size differs: {x.shape} vs {r.shape}")
        err = np.abs(r - transform(x, chosen))
        moved = np.abs(r - x).mean()
        print(f"{stem}: mean error {err.mean():.4f}, p99 {np.percentile(err, 99):.4f}, "
              f"frame moved {moved:.4f}")
        if moved < 0.002:
            print("FAIL: rendered frame equals the input, the LUT did not apply")
        elif err.mean() > 0.002:
            print("FAIL: rendered frame differs from the LUT; check node, LUT path and color space")
        else:
            print("OK")
        return

    ramp = np.linspace(0, 1, 11)[:, None].repeat(3, 1)
    # Toning and chromatic adaptation tint grays on purpose, so check every other stage.
    neutral = [n for n, _ in STAGES if n not in ("toning", "chromatic_adaptation")]
    drift = np.abs(np.diff(transform(ramp, params, neutral), axis=1)).max()
    print(f"gray-ramp channel drift without toning {drift:.4f}")
    if drift > 0.02:
        print("WARNING: neutral grays pick up a tint; check rgb_mixer rows")

    out_dir = Path(a.preview_dir) if a.preview_dir else d / "preview"
    for stem, p in variants(params):
        cube = d / f"{stem}.cube"
        write_cube(cube, p, a.size, f'{params.get("title", d.name)} {stem}')
        print(cube)
        ca = p.get("chromatic_adaptation")
        if ca and ca.get("enabled", True):
            # The node tree has no CA node; node 5 runs in Linear, so its slope carries
            # the white point of the CAT (off-diagonal terms are dropped).
            # Normalised so the largest channel is 1: a slope above 1 pushed R into the
            # ceiling on bright skies (test_film_looks, Gold 1.105).
            gains = ca_matrix(ca) @ np.ones(3)
            gains = gains / gains.max()
            print(f"  CA {ca['source_k']}K -> {ca['target_k']}K: node 5 slope x "
                  + " ".join(f"{g:.3f}" for g in gains))
        for src in a.preview:
            out_dir.mkdir(parents=True, exist_ok=True)
            x = load_png(src)
            dst = out_dir / f"{Path(src).stem}_{stem}.png"
            save_png(dst, np.concatenate([x, transform(x, p)], axis=1))


if __name__ == "__main__":
    sys.exit(main())
