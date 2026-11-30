"""成片与音轨的量化验收。

三张表（都在实战中验证过有效）：
- 逐镜 RMS 覆盖表：判断"哪一镜没声音"
- 切点帧差表：判断"过渡是否生硬"
- 爆点峰值突出度：判断"卡点音效是否被环境音盖住"
另附黑帧、时长、峰值检查。

所有指标都返回"通过/不通过"，供流水线做闸门。
"""
import json
import os
import subprocess

import numpy as np

SR = 44100


def _decode_gray(path, width=64, height=64):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={width}:{height}",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    n = len(raw) // (width * height)
    if n == 0:
        return np.zeros((0, height, width), dtype=np.float32)
    return np.frombuffer(raw[: n * width * height], dtype=np.uint8).reshape(n, height, width).astype(np.float32)


def _decode_stereo(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-acodec", "pcm_f32le",
         "-ar", str(SR), "-"], capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.float32)
    if a.size % 2:
        a = a[:-1]
    return a.reshape(-1, 2)


def rms_db(x):
    v = float(np.sqrt(np.mean(x ** 2))) if x.size else 0.0
    return 20 * np.log10(v) if v > 1e-9 else -99.0


def peak_db(x):
    v = float(np.max(np.abs(x))) if x.size else 0.0
    return 20 * np.log10(v) if v > 1e-9 else -99.0


def shot_coverage(audio_path, shots, threshold=-34.0):
    """逐镜 RMS 覆盖表。低于阈值的镜头视为"缺音效"。"""
    a = _decode_stereo(audio_path)
    rows = []
    for s in shots:
        sid = s["shot_id"]
        start = int(float(s["start_s"]) * SR)
        end = int((float(s["start_s"]) + float(s["duration_s"])) * SR)
        r = rms_db(a[start:end])
        rows.append({"shot_id": sid, "start_s": s["start_s"], "rms_db": round(float(r), 1),
                     "ok": bool(r > threshold)})
    weak = [r["shot_id"] for r in rows if not r["ok"]]
    return {"rows": rows, "weak": weak, "pass": bool(not weak), "threshold_db": float(threshold)}


def cut_jumps(video_path, shots, fps=30, big=30.0):
    """切点处的最大帧间差异。判断过渡是否生硬。"""
    frames = _decode_gray(video_path)
    if len(frames) < 3:
        return {"rows": [], "pass": False, "max": 99.0}
    d = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2))
    rows = []
    for s in shots[1:]:
        idx = int(float(s["start_s"]) * fps)
        win = d[max(0, idx - 9): idx + 2]
        m = float(win.max()) if len(win) else 0.0
        rows.append({"at_s": s["start_s"], "max_frame_diff": round(float(m), 1), "ok": bool(m < big)})
    over = int((d > big).sum())
    return {"rows": rows, "pass": bool(over == 0), "max": float(d.max()),
            "mean": float(d.mean()), "frames_over_threshold": over, "threshold": big}


def cue_prominence(audio_path, cues, min_gain_db=3.0):
    """音效 cue 相对该镜基线的峰值突出度。"""
    a = _decode_stereo(audio_path)
    rows = []
    for c in cues:
        if c.get("kind") == "bed":
            continue
        t = float(c.get("at_s", 0))
        ev = peak_db(a[int(t * SR): int((t + 0.6) * SR)])
        base = rms_db(a[int(max(0, t - 1.0) * SR): int(max(0, t - 0.05) * SR)])
        gain = ev - base
        rows.append({"name": c.get("name"), "at_s": t, "peak_db": round(ev, 1),
                     "base_db": round(base, 1), "gain_db": round(float(gain), 1),
                     "ok": bool(gain >= min_gain_db)})
    weak = [r for r in rows if not r["ok"]]
    return {"rows": rows, "weak": weak, "pass": bool(len(weak) == 0), "min_gain_db": float(min_gain_db)}


def black_frames(video_path, min_duration=0.1):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", video_path,
                        "-vf", f"blackdetect=d={min_duration}:pix_th=0.10",
                        "-f", "null", "-"], capture_output=True, text=True)
    hits = [l for l in p.stderr.splitlines() if "black_start" in l]
    return {"count": len(hits), "pass": not hits, "detail": hits[:5]}


def media_info(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:stream=codec_type,width,height,r_frame_rate",
                          "-of", "json", path], capture_output=True, text=True).stdout
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {}


def check_final(video_path, expect_duration=None, fps=30, res=(1080, 1920)):
    """成片硬性检查：时长、分辨率、帧率、音轨、黑帧。"""
    info = media_info(video_path)
    dur = float(info.get("format", {}).get("duration", 0))
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    issues = []
    if expect_duration and abs(dur - expect_duration) > 1.0 / fps + 0.01:
        issues.append(f"时长 {dur:.3f}s 偏离目标 {expect_duration}s")
    if (v.get("width"), v.get("height")) != res:
        issues.append(f"分辨率 {v.get('width')}x{v.get('height')} ≠ {res[0]}x{res[1]}")
    if not a:
        issues.append("缺少音轨")
    bf = black_frames(video_path)
    if not bf["pass"]:
        issues.append(f"检出 {bf['count']} 处黑帧")
    return {"duration_s": round(float(dur), 3), "width": v.get("width"), "height": v.get("height"),
            "fps": v.get("r_frame_rate"), "has_audio": bool(a), "black_frames": bf,
            "issues": issues, "pass": not issues}

def check_keyframe(path, aspect=9 / 16, tolerance=0.02):
    """关键帧客观校验：文件有效、比例正确（不要求绝对尺寸，模型偶尔返回更大分辨率）。"""
    if not os.path.exists(path) or os.path.getsize(path) < 10000:
        return {"ok": False, "reason": "文件缺失或过小", "path": path}
    info = media_info(path)
    v = next((x for x in info.get("streams", []) if x.get("codec_type") == "video"), {})
    w, h = v.get("width"), v.get("height")
    if not w or not h:
        return {"ok": False, "reason": "无法读取尺寸", "path": path}
    r = w / h
    if abs(r - aspect) > tolerance:
        return {"ok": False, "reason": f"比例 {w}x{h} 偏离 {aspect:.3f}", "width": w, "height": h, "path": path}
    return {"ok": True, "width": w, "height": h, "reason": "", "path": path}
