"""Bake a luma-only highlight curve after a .cube LUT.

Whites: Y' = Y + k*(Y-0.5)^2*(1-Y) for Y > 0.5. Shadows: Y' = Y - s*Y*(0.5-Y)^2 for Y < 0.5.
Rec.709 Y'CbCr, Cb/Cr kept. k <= 4 and s <= 4 keep it monotonic.
Usage: luma_white_curve.py in.cube out.cube --k 2 --s 2
"""
import argparse
import numpy as np

def read_cube(path):
    size, rows, head = None, [], []
    for line in open(path, encoding="utf-8", errors="replace"):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.upper().startswith("LUT_3D_SIZE"):
            size = int(s.split()[1]); continue
        if s[0].isalpha():
            head.append(s); continue
        rows.append([float(v) for v in s.split()[:3]])
    return size, [h for h in head if not h.upper().startswith("TITLE")], np.array(rows)

def curve(y, k, s=0.0):
    d = np.clip(y - 0.5, 0, None)
    e = np.clip(0.5 - y, 0, None)
    return y + k * d * d * (1 - y) - s * e * e * y

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("--k", type=float, default=2.0)
    ap.add_argument("--s", type=float, default=0.0)
    a = ap.parse_args()
    size, head, rgb = read_cube(a.src)
    r, g, b = rgb.T
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    cb, cr = (b - y) / 1.8556, (r - y) / 1.5748
    y2 = curve(np.clip(y, 0, 1), a.k, a.s)
    r2, b2 = y2 + 1.5748 * cr, y2 + 1.8556 * cb
    g2 = (y2 - 0.2126 * r2 - 0.0722 * b2) / 0.7152
    out = np.clip(np.stack([r2, g2, b2], 1), 0, 1)
    with open(a.dst, "w", newline="\n") as f:
        f.write(f'TITLE "{a.dst}"\n')
        for h in head:
            f.write(h + "\n")
        f.write(f"LUT_3D_SIZE {size}\n")
        for row in out:
            f.write(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}\n")
    pts = " ".join(f"{v}->{curve(np.array(v), a.k, a.s):.3f}" for v in (0.05, 0.1, 0.2, 0.3, 0.7, 0.8, 0.9))
    print(f"{a.dst}: {len(out)} rows, k={a.k}, s={a.s}, Y {pts}")

if __name__ == "__main__":
    main()
