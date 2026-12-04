"""Đo độ rung của từng cảnh trên timeline bằng proxy.

PY tools/shake.py <items.json> <thư mục proxy> --out <kết quả.json>

items.json: danh sách {name, start, end, src_start, src_end, src_fps}. src_* là frame nguồn,
end loại trừ, như GetSourceStartFrame/GetSourceEndFrame.

Mỗi cặp frame liền nhau: phase correlation trên ảnh xám 480x270 cho ra độ dời (dx, dy).
Cộng dồn thành quỹ đạo, làm mượt bằng trung bình trượt 0,5 s. Phần còn lại sau khi trừ quỹ
đạo mượt là rung. Kết quả tính theo % chiều rộng khung:
- jitter_rms: RMS rung (chỉ số chính).
- jitter_p95: rung đỉnh, phân vị 95.
- pan: tốc độ chuyển động mượt trung bình, %/giây (pan/tilt có chủ ý).
"""
import argparse, json, os, subprocess, sys
import numpy as np, cv2

W, H = 480, 270


def frames(path, t0, n):
    cmd = ['ffmpeg', '-v', 'error', '-ss', '%.4f' % t0, '-i', path, '-frames:v', str(n),
           '-vf', 'scale=%d:%d,format=gray' % (W, H), '-f', 'rawvideo', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    k = len(raw) // (W * H)
    return np.frombuffer(raw[:k * W * H], np.uint8).reshape(k, H, W).astype(np.float32)


def measure(fr, fps):
    win = cv2.createHanningWindow((W, H), cv2.CV_32F)
    d = [cv2.phaseCorrelate(a, b, win)[0] for a, b in zip(fr, fr[1:])]
    if len(d) < 4:
        return None
    d = np.array(d)
    tr = np.cumsum(d, axis=0)
    k = max(3, int(round(fps * 0.5)) | 1)
    pad = np.pad(tr, ((k // 2, k // 2), (0, 0)), mode='edge')
    sm = np.stack([np.convolve(pad[:, i], np.ones(k) / k, mode='valid') for i in range(2)], 1)
    res = np.hypot(*(tr - sm).T) / W * 100
    vel = np.hypot(*np.diff(sm, axis=0).T) * fps / W * 100
    return dict(jitter_rms=round(float(np.sqrt((res ** 2).mean())), 3),
                jitter_p95=round(float(np.percentile(res, 95)), 3),
                pan=round(float(vel.mean()), 2) if len(vel) else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('items'); ap.add_argument('proxy'); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    items = json.load(open(a.items, encoding='utf-8'))
    out = []
    for it in items:
        base = os.path.splitext(it['name'])[0]
        p = next((q for q in (os.path.join(a.proxy, base + e) for e in ('.mp4', '.mov')) if os.path.exists(q)), '')
        fps = it.get('src_fps', 59.94)
        n = int(it['src_end'] - it['src_start'])
        m = measure(frames(p, it['src_start'] / fps, n), fps) if os.path.exists(p) else None
        row = dict(it, **(m or {'error': 'no proxy or too short'}))
        out.append(row)
        print(base, it['start'], n, m, flush=True)
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    sys.exit(main())
