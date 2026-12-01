#!/usr/bin/env python3
"""Track one element across frames and fit its easing curve.

Usage:
  python3 -I measure_motion.py <frames_dir> <first> <last> --mode bright|dark|color [--color #rrggbb]
         [--tol 40] [--roi x,y,w,h] [--fps 30]

frames_dir is the frames/ folder from analyze_reference.py (480 px wide).
Finds the element as the pixels brighter/darker than the background or close to --color, optionally
inside an ROI, and reports per-frame centroid, size (scale) and the best-fitting easing for x, y and scale.
Coordinates are reported both in analysis pixels and as a fraction of frame width/height.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

EASINGS = {
    "linear": lambda t: t,
    "easeInQuad": lambda t: t * t,
    "easeOutQuad": lambda t: 1 - (1 - t) ** 2,
    "easeInOutQuad": lambda t: np.where(t < .5, 2 * t * t, 1 - (-2 * t + 2) ** 2 / 2),
    "easeInCubic": lambda t: t ** 3,
    "easeOutCubic": lambda t: 1 - (1 - t) ** 3,
    "easeInOutCubic": lambda t: np.where(t < .5, 4 * t ** 3, 1 - (-2 * t + 2) ** 3 / 2),
    "easeOutQuart": lambda t: 1 - (1 - t) ** 4,
    "easeInOutQuart": lambda t: np.where(t < .5, 8 * t ** 4, 1 - (-2 * t + 2) ** 4 / 2),
    "easeOutQuint": lambda t: 1 - (1 - t) ** 5,
    "easeOutExpo": lambda t: np.where(t >= 1, 1, 1 - 2 ** (-10 * t)),
    "easeInOutExpo": lambda t: np.where(t <= 0, 0, np.where(t >= 1, 1, np.where(
        t < .5, 2 ** (20 * t - 10) / 2, (2 - 2 ** (-20 * t + 10)) / 2))),
    "easeOutBack": lambda t: 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2,
}


def spring(t, damping, freq):
    """Normalized under-damped spring (overshoot + settle), t in 0..1."""
    w = 2 * np.pi * freq
    return 1 - np.exp(-damping * w * t) * np.cos(w * np.sqrt(max(1 - damping ** 2, 1e-6)) * t)


def fit(values):
    v = np.asarray(values, float)
    if len(v) < 4 or np.ptp(v) < 1.0:
        return {"curve": "no significant movement", "error": 0.0}
    t = np.linspace(0, 1, len(v))
    a, b = v[0], v[-1]
    if abs(b - a) < 1e-6:
        return {"curve": "returns to start (loop / bounce)", "error": None}
    norm = (v - a) / (b - a)
    best = []
    for name, f in EASINGS.items():
        best.append((float(np.sqrt(np.mean((norm - f(t)) ** 2))), name))
    for d in (0.2, 0.3, 0.4, 0.5, 0.7):
        for fr in (0.8, 1.0, 1.5, 2.0, 3.0):
            best.append((float(np.sqrt(np.mean((norm - spring(t, d, fr)) ** 2))),
                         f"spring(damping={d}, freq={fr} cycles/duration)"))
    best.sort()
    overshoot = float(max(norm.max() - 1, 0))
    return {"curve": best[0][1], "error": round(best[0][0], 4),
            "runner_up": best[1][1], "overshoot": round(overshoot, 3),
            "from": round(float(a), 2), "to": round(float(b), 2)}


def mask_for(img, mode, color, tol, roi):
    a = np.asarray(img.convert("RGB"), np.float32)
    if roi:
        x, y, w, h = roi
        sub = a[y:y + h, x:x + w]
    else:
        x = y = 0
        sub = a
    if mode == "color":
        c = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
        m = np.sqrt(((sub - c) ** 2).sum(-1)) < tol
    else:
        g = sub.mean(-1)
        bg = np.median(g)
        m = g > bg + tol if mode == "bright" else g < bg - tol
    return m, x, y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames_dir")
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("--mode", choices=["bright", "dark", "color"], default="bright")
    ap.add_argument("--color", default="#ffffff")
    ap.add_argument("--tol", type=float, default=40)
    ap.add_argument("--roi")
    ap.add_argument("--fps", type=float, default=30)
    a = ap.parse_args()
    roi = tuple(int(v) for v in a.roi.split(",")) if a.roi else None
    d = Path(a.frames_dir)
    rows = []
    W = H = None
    for i in range(a.first, a.last + 1):
        f = d / f"f_{i + 1:06d}.jpg"  # ffmpeg numbers from 1
        if not f.exists():
            break
        img = Image.open(f)
        W, H = img.size
        m, ox, oy = mask_for(img, a.mode, a.color, a.tol, roi)
        ys, xs = np.nonzero(m)
        if len(xs) < 4:
            rows.append({"frame": i, "found": False})
            continue
        rows.append({"frame": i, "t": round(i / a.fps, 3), "found": True,
                     "cx": round(float(xs.mean()) + ox, 2), "cy": round(float(ys.mean()) + oy, 2),
                     "w": int(np.ptp(xs) + 1), "h": int(np.ptp(ys) + 1), "area": int(len(xs))})
    found = [r for r in rows if r["found"]]
    if not found:
        print(json.dumps({"error": "element not found; adjust --mode/--color/--tol/--roi"}))
        return
    # movement window: from first to last frame where position or size actually changes
    cx = np.array([r["cx"] for r in found]); cy = np.array([r["cy"] for r in found])
    sc = np.sqrt(np.array([r["area"] for r in found], float))
    sp = np.abs(np.diff(cx)) + np.abs(np.diff(cy)) + np.abs(np.diff(sc))
    moving = np.nonzero(sp > 0.3)[0]
    s0, s1 = (int(moving[0]), int(moving[-1]) + 1) if len(moving) else (0, len(found) - 1)
    out = {
        "frame_size": [W, H],
        "frames_tracked": len(found),
        "frames_missing": len(rows) - len(found),
        "movement_frames": [found[s0]["frame"], found[s1]["frame"]],
        "movement_duration_s": round((found[s1]["frame"] - found[s0]["frame"]) / a.fps, 3),
        "hold_before_frames": s0, "hold_after_frames": len(found) - 1 - s1,
        "x": fit(cx[s0:s1 + 1]), "y": fit(cy[s0:s1 + 1]), "scale": fit(sc[s0:s1 + 1]),
        "x_frac": [round(cx[s0] / W, 3), round(cx[s1] / W, 3)],
        "y_frac": [round(cy[s0] / H, 3), round(cy[s1] / H, 3)],
        "per_frame": rows,
    }
    summary = {k: v for k, v in out.items() if k != "per_frame"}
    print(json.dumps(summary, indent=2))
    Path(d.parent / f"track_{a.first}_{a.last}.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
