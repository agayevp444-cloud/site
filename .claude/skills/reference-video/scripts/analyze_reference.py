#!/usr/bin/env python3
"""Frame-level breakdown of a reference video.

Usage: python3 -I analyze_reference.py <video> <out_dir> [--scene 0.3] [--max-frames 3000]

Writes into <out_dir>:
  frames/f_000123.jpg   every decoded frame (downscaled to 480 px wide) for exact measurement
  sheets/shot_XX.jpg    contact sheet per shot (every frame up to 48, else evenly sampled)
  keys/shot_XX_{in,mid,out}.jpg  full-resolution first / middle / last frame of each shot
  cuts/cut_XX.jpg       the 3 frames before and after each cut, side by side
  motion.png            motion-energy curve with cuts (red) and audio onsets (blue)
  report.json, report.md

Needs ffmpeg/ffprobe on PATH, Pillow and numpy. Reads only the given file.
"""
import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    if r.returncode != 0:
        sys.exit(f"ffprobe failed: {r.stderr.strip()}")
    info = json.loads(r.stdout)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if v is None:
        sys.exit("no video stream")
    num, den = (v.get("avg_frame_rate") or v.get("r_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den) if float(den) else 30.0
    duration = float(info["format"].get("duration") or v.get("duration") or 0)
    rotation = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rotation = int(sd["rotation"])
    return {
        "width": int(v["width"]),
        "height": int(v["height"]),
        "fps": round(fps, 3),
        "duration": round(duration, 3),
        "video_codec": v.get("codec_name"),
        "pix_fmt": v.get("pix_fmt"),
        "rotation": rotation,
        "has_audio": a is not None,
        "audio_codec": a.get("codec_name") if a else None,
        "sample_rate": int(a["sample_rate"]) if a and a.get("sample_rate") else None,
        "bitrate": int(info["format"]["bit_rate"]) if info["format"].get("bit_rate") else None,
    }


def extract_frames(path, out, max_frames):
    out.mkdir(parents=True, exist_ok=True)
    r = run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "scale=480:-2", "-vsync", "0",
             "-frames:v", str(max_frames), "-q:v", "3", str(out / "f_%06d.jpg")])
    if r.returncode != 0:
        sys.exit(f"frame extraction failed: {r.stderr.strip()}")
    return sorted(out.glob("f_*.jpg"))


def frame_stats(frames):
    """Per-frame grayscale arrays -> motion energy (mean abs diff) and histogram distance."""
    energy, histd, luma = [0.0], [0.0], []
    prev, prev_hist = None, None
    for f in frames:
        img = Image.open(f).convert("RGB")
        g = np.asarray(img.convert("L").resize((160, 90)), dtype=np.float32)
        hsv = np.asarray(img.convert("HSV").resize((160, 90)))
        hist = np.concatenate([np.histogram(hsv[..., c], bins=16, range=(0, 255))[0] for c in range(3)])
        hist = hist / max(hist.sum(), 1)
        luma.append(float(g.mean()))
        if prev is not None:
            energy.append(float(np.abs(g - prev).mean()))
            histd.append(float(0.5 * np.abs(hist - prev_hist).sum()))
        prev, prev_hist = g, hist
    return np.array(energy), np.array(histd), np.array(luma)


def detect_cuts(histd, luma, fps, threshold):
    """Hard cuts = an isolated one-frame spike in histogram distance.

    Fades and dissolves raise the distance over many consecutive frames, so a spike only counts
    when its neighbours are under half its height. Those gradual stretches are returned separately.
    """
    cuts, n = [], len(histd)
    min_gap = max(int(fps * 0.25), 2)
    for i in range(1, n):
        h = histd[i]
        lo, hi = max(1, i - int(fps)), min(n, i + int(fps))
        local = max(float(np.median(histd[lo:hi])), 0.005)
        # absolute jump, or a moderate jump that towers over the shot's own frame-to-frame noise
        if not (h >= threshold or (h >= 0.4 * threshold and h > 12 * local)):
            continue
        before = histd[i - 1] if i - 1 >= 1 else 0.0
        after = histd[i + 1] if i + 1 < n else 0.0
        if before < 0.5 * h and after < 0.5 * h and h > 4 * local:
            if not cuts or i - cuts[-1] >= min_gap:
                cuts.append(i)
    return cuts


def detect_gradual(luma, histd, cuts, fps):
    """Fades to/from black or white: luma moving steadily toward an extreme over >= 0.2 s."""
    out, n, i = [], len(luma), 1
    min_len = max(int(fps * 0.2), 3)
    d = np.diff(luma, prepend=luma[0])
    while i < n:
        if abs(d[i]) > 0.8 and i not in cuts:
            sign, j = np.sign(d[i]), i
            while j + 1 < n and np.sign(d[j + 1]) == sign and abs(d[j + 1]) > 0.3 and (j + 1) not in cuts:
                j += 1
            if j - i + 1 >= min_len:
                end_l = luma[j]
                if sign < 0 and end_l < 25:
                    kind = "fade to black"
                elif sign > 0 and luma[i - 1] < 25:
                    kind = "fade from black"
                elif sign > 0 and end_l > 230:
                    kind = "fade to white / flash"
                else:
                    kind = None  # brightness change from a camera move or light, not a transition
                if kind:
                        out.append({"kind": kind, "frames": [i - 1, j], "start_s": round((i - 1) / fps, 3),
                                "end_s": round(j / fps, 3), "length_s": round((j - i + 2) / fps, 3)})
            i = j + 1
        else:
            i += 1
    return out


def classify_motion(e):
    """Shape of motion inside a shot from its energy curve."""
    if len(e) < 4 or e.max() < 0.5:
        return "static / hold"
    e = e / e.max()
    k = max(len(e) // 4, 1)
    start, middle, end = e[:k].mean(), e[k:-k].mean() if len(e) > 2 * k else e.mean(), e[-k:].mean()
    peak_at = int(np.argmax(e)) / max(len(e) - 1, 1)
    cv = e.std() / max(e.mean(), 1e-6)
    if cv < 0.25:
        return "constant speed (linear / continuous camera move)"
    if start < middle * 0.6 and end < middle * 0.6:
        return f"ease-in-out (peak at {peak_at:.0%} of shot)"
    if start < end * 0.6:
        return "ease-in (accelerates)"
    if end < start * 0.6:
        return "ease-out (decelerates / settles)"
    if cv > 1.0:
        return f"bursty: discrete hits/pops (peak at {peak_at:.0%})"
    return f"variable (peak at {peak_at:.0%})"


def palette(img_path, k=6):
    img = Image.open(img_path).convert("RGB").resize((160, 90))
    q = img.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: k * 3]
    counts = sorted(q.getcolors(), reverse=True)
    out = []
    total = sum(c for c, _ in counts)
    for c, idx in counts:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        out.append({"hex": f"#{r:02x}{g:02x}{b:02x}", "share": round(c / total, 3)})
    return out


def audio_onsets(path, has_audio, sr=22050, hop_s=0.01):
    """Onsets from a 10 ms RMS envelope: a sharp rise in log energy above the recent baseline."""
    if not has_audio:
        return [], []
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr),
                        "-f", "s16le", "-"], capture_output=True, check=False)
    pcm = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    hop = int(sr * hop_s)
    if len(pcm) < hop * 10:
        return [], []
    frames = pcm[: len(pcm) // hop * hop].reshape(-1, hop)
    rms = np.sqrt((frames ** 2).mean(axis=1)) + 1e-6
    db = 20 * np.log10(rms)
    flux = np.maximum(np.diff(db, prepend=db[0]), 0)
    onsets, last = [], -1.0
    if db[:3].max() > -30:  # sound already present at the first frame
        onsets.append(0.0)
        last = 0.0
    for i in range(3, len(db)):
        base = np.median(db[max(0, i - 30):i])
        rise = db[i] - db[max(0, i - 3)]
        if rise > 6 and db[i] > base + 6 and db[i] > -45 and flux[i] >= flux[max(0, i - 1)]:
            t = i * hop_s
            if t - last > 0.08:
                # walk back to the start of the rise so the onset is not late
                k = i
                while k > 0 and db[k - 1] < db[k] - 1:
                    k -= 1
                onsets.append(round(k * hop_s, 3))
                last = t
    env = list(zip((np.arange(len(db)) * hop_s).round(3).tolist(), db.round(1).tolist()))
    return onsets, env


def tempo_from_onsets(onsets):
    if len(onsets) < 4:
        return None
    iv = np.diff(onsets)
    iv = iv[(iv > 0.25) & (iv < 2.0)]
    if len(iv) < 3:
        return None
    beat = float(np.median(iv))
    return round(60 / beat, 1)


def contact_sheet(paths, dest, cols=8, label_fps=None, first_index=0):
    if not paths:
        return
    if len(paths) > 48:
        idx = np.linspace(0, len(paths) - 1, 48).round().astype(int)
        chosen = [(int(i), paths[int(i)]) for i in idx]
    else:
        chosen = list(enumerate(paths))
    w, h = Image.open(chosen[0][1]).size
    tw, th = 240, int(240 * h / w)
    rows = math.ceil(len(chosen) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * (th + 16)), "black")
    d = ImageDraw.Draw(sheet)
    for n, (i, p) in enumerate(chosen):
        x, y = (n % cols) * tw, (n // cols) * (th + 16)
        sheet.paste(Image.open(p).convert("RGB").resize((tw, th)), (x, y))
        fi = first_index + i
        txt = f"#{fi}" + (f"  {fi / label_fps:.2f}s" if label_fps else "")
        d.text((x + 3, y + th + 2), txt, fill="white")
    sheet.save(dest, quality=88)


def full_res_frame(path, t, dest):
    run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1", "-q:v", "2", "-y", str(dest)])


def motion_plot(energy, cuts, onsets, fps, dest):
    W, H = 1600, 300
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    n = len(energy)
    if n < 2:
        img.save(dest)
        return
    keep = np.ones(n, bool)
    for c in cuts:
        keep[max(0, c - 1):c + 2] = False
    m = max(np.percentile(energy[keep], 99) * 1.15 if keep.any() else energy.max(), 1e-6)
    energy = np.minimum(energy, m)
    pts = [(int(i / (n - 1) * (W - 1)), int(H - 20 - energy[i] / m * (H - 40))) for i in range(n)]
    for c in cuts:
        x = int(c / (n - 1) * (W - 1))
        d.line([(x, 0), (x, H)], fill=(220, 40, 40), width=2)
    dur = n / fps
    for t in onsets:
        x = int(t / dur * (W - 1))
        d.line([(x, H - 18), (x, H)], fill=(40, 80, 220), width=2)
    d.line(pts, fill="black", width=2)
    for s in range(int(dur) + 1):
        x = int(s / dur * (W - 1))
        d.text((x + 2, 2), f"{s}s", fill=(90, 90, 90))
    img.save(dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--scene", type=float, default=0.3, help="histogram-jump threshold for a cut (0-1)")
    ap.add_argument("--max-frames", type=int, default=3000)
    a = ap.parse_args()

    src, out = Path(a.video).resolve(), Path(a.out).resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    meta = probe(src)
    fps = meta["fps"]

    frames = extract_frames(src, out / "frames", a.max_frames)
    truncated = len(frames) >= a.max_frames
    energy, histd, luma = frame_stats(frames)
    raw_cuts = detect_cuts(histd, luma, fps, a.scene)
    gradual = detect_gradual(luma, histd, [], fps)
    # a spike at the start or end of a fade is the fade, not a cut
    cuts = [c for c in raw_cuts
            if not any(g["frames"][0] - 1 <= c <= g["frames"][1] + 2 for g in gradual)]
    onsets, _ = audio_onsets(src, meta["has_audio"])
    bpm = tempo_from_onsets(onsets)
    if meta["has_audio"]:
        r = run(["ffmpeg", "-v", "info", "-nostats", "-i", str(src), "-vn", "-af", "ebur128", "-f", "null", "-"])
        m = re.findall(r"I:\s*(-?[\d.]+) LUFS", r.stderr)
        meta["integrated_loudness_lufs"] = float(m[-1]) if m else None

    cut_kinds = []
    calm = float(np.median(energy)) or 1e-6
    for c in cuts:
        around = np.concatenate([energy[max(1, c - 3):c], energy[c + 1:c + 4]])
        cut_kinds.append("whip (motion-blurred move)" if len(around) and np.median(around) > 4 * calm else "hard cut")
    bounds = [0] + cuts + [len(frames)]
    shots = []
    for s in range(len(bounds) - 1):
        f0, f1 = bounds[s], bounds[s + 1]
        if f1 <= f0:
            continue
        seg = energy[f0 + 1:f1] if f1 - f0 > 1 else energy[f0:f1]
        mid = (f0 + f1 - 1) // 2
        sid = len(shots) + 1
        (out / "sheets").mkdir(exist_ok=True)
        (out / "keys").mkdir(exist_ok=True)
        contact_sheet(frames[f0:f1], out / "sheets" / f"shot_{sid:02d}.jpg", label_fps=fps, first_index=f0)
        for tag, fi in (("in", f0), ("mid", mid), ("out", f1 - 1)):
            full_res_frame(src, fi / fps + 0.5 / fps, out / "keys" / f"shot_{sid:02d}_{tag}.jpg")
        fade = ", ".join(g["kind"] for g in gradual if g["frames"][1] >= f0 and g["frames"][0] < f1) or None
        t0, t1 = f0 / fps, f1 / fps
        near = [o for o in onsets if abs(o - t0) <= 2.0 / fps]
        shots.append({
            "shot": sid,
            "frames": [f0, f1 - 1],
            "start_s": round(t0, 3),
            "end_s": round(t1, 3),
            "length_s": round(t1 - t0, 3),
            "length_frames": f1 - f0,
            "motion": classify_motion(seg),
            "mean_motion_energy": round(float(seg.mean()) if len(seg) else 0.0, 2),
            "fade": fade,
            "cut_on_audio_onset": bool(near) if s > 0 else None,
            "enters_by": cut_kinds[s - 1] if s > 0 else "start",
            "palette_mid": palette(frames[mid]),
        })

    (out / "cuts").mkdir(exist_ok=True)
    for n, c in enumerate(cuts, 1):
        win = frames[max(0, c - 3):min(len(frames), c + 3)]
        contact_sheet(win, out / "cuts" / f"cut_{n:02d}.jpg", cols=6, label_fps=fps, first_index=max(0, c - 3))

    motion_plot(energy, cuts, onsets, fps, out / "motion.png")

    lengths = [s["length_s"] for s in shots]
    report = {
        "source": src.name,
        "meta": meta,
        "frames_analyzed": len(frames),
        "truncated": truncated,
        "cuts_at_frames": cuts,
        "cuts_at_s": [round(c / fps, 3) for c in cuts],
        "cut_kinds": cut_kinds,
        "hard_cuts": cut_kinds.count("hard cut"),
        "whips": len(cut_kinds) - cut_kinds.count("hard cut"),
        "still_camera_frames_pct": round(100 * float(np.mean(energy[1:] < 0.6)), 1) if len(energy) > 1 else None,
        "shot_count": len(shots),
        "avg_shot_length_s": round(float(np.mean(lengths)), 3) if lengths else None,
        "gradual_transitions": gradual,
        "audio_onsets_s": onsets,
        "estimated_bpm": bpm,
        "cuts_on_onsets": sum(1 for s in shots if s["cut_on_audio_onset"]),
        "shots": shots,
    }
    (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))

    report_still = report["still_camera_frames_pct"]
    md = [f"# Reference breakdown: {src.name}", "",
          f"{meta['width']}x{meta['height']} · {fps} fps · {meta['duration']} s · {len(frames)} frames"
          + (" (TRUNCATED)" if truncated else ""),
          (f"Loudness: {meta.get('integrated_loudness_lufs')} LUFS" if meta.get("integrated_loudness_lufs") is not None else "Audio: none"),
          f"Transitions: {cut_kinds.count('hard cut')} hard cut(s), {len(cut_kinds) - cut_kinds.count('hard cut')} whip(s) · "
          f"still-camera frames: {report_still}%",
          f"Shots: {len(shots)} · avg {report['avg_shot_length_s']} s · audio onsets: {len(onsets)}"
          + (f" · ~{bpm} BPM" if bpm else "")
          + (f" · cuts on onsets: {report['cuts_on_onsets']}/{max(len(shots) - 1, 0)}" if onsets else ""),
          "", *([f"Gradual transitions: " + "; ".join(f"{g['kind']} {g['start_s']}–{g['end_s']}s" for g in gradual), ""] if gradual else []),
          "| # | frames | start–end (s) | len | enters by | motion | fade | on beat | palette |",
          "|---|---|---|---|---|---|---|---|---|"]
    for s in shots:
        pal = " ".join(p["hex"] for p in s["palette_mid"][:4])
        md.append(f"| {s['shot']} | {s['frames'][0]}–{s['frames'][1]} | {s['start_s']}–{s['end_s']} | "
                  f"{s['length_s']}s | {s['enters_by']} | {s['motion']} | {s['fade'] or ''} | "
                  f"{'' if s['cut_on_audio_onset'] is None else ('yes' if s['cut_on_audio_onset'] else 'no')} | {pal} |")
    md += ["", "Files: sheets/ (per-shot contact sheets), keys/ (full-res in/mid/out), cuts/ (±3 frames "
           "around each cut), frames/ (every frame, 480 px), motion.png (black = motion energy, red = cuts, "
           "blue = audio onsets)."]
    (out / "report.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
