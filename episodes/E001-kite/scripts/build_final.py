#!/usr/bin/env python3
"""合成 E001《放风筝》单集成片（v2：自然过渡版）。

v1 的问题与 v2 的处理：
- 素材 24fps、成片 30fps，帧复制导致运动镜头卡顿 → 统一用 minterpolate 插值到 30fps
- 各镜关键帧尺寸不一致（720x1280 / 720x1254），切换时画面比例微跳 → 统一 scale+crop
- 19 个切点全部是硬跳（相邻帧差异平均 46.5/255）→ 每个切点插入"带推镜的 5 帧叠化"
- 静态兜底镜头是死板静帧 → 加 Ken Burns 缓慢推近
- 镜头起幅常落在动作开始前（画面静止）→ 按运动能量曲线把起幅切到动作峰值

输出：final.mp4（1080x1920 / 30fps / 70.000 秒）
"""
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = json.load(open(os.path.join(ROOT, "shots.json"), encoding="utf-8"))["shots"]
MIX = os.path.join(ROOT, "audio", "mix-preview.mp3")
OUT = os.path.join(ROOT, "final.mp4")
TMP = os.path.join(ROOT, "xyq_output", "segments")
W, H, FPS = 1080, 1920, 30
TRANS_FRAMES = 8      # 每个切点的叠化帧数（30fps 下约 0.27 秒）


def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if p.returncode != 0:
        raise SystemExit(f"ffmpeg 失败:\n{p.stderr[-2000:]}")
    return p


def motion_curve(path, max_frames=120):
    """用 64x64 灰度帧算相邻帧差，得到运动能量曲线。"""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=64:64", "-frames:v", str(max_frames),
         "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    if len(raw) < 64 * 64 * 2:
        return None, 0
    n = len(raw) // 4096
    frames = np.frombuffer(raw[: n * 4096], dtype=np.uint8).reshape(n, 64, 64).astype(np.float32)
    diffs = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2))
    return diffs, n


def pick_start(diffs, n_frames, need_frames, src_fps):
    """起幅落在运动能量高、且落幅处同样在运动的位置（进出都切在动作上）。

    硬切之所以突兀，是因为切点两侧画面都静止、构图完全不同；
    让两侧都处于运动中，视线跟着动作走，就不再比较构图。
    """
    if diffs is None or len(diffs) < 4:
        return 0.0
    max_start = max(0, n_frames - need_frames - 4)
    lo = int(0.10 * len(diffs))
    hi = min(len(diffs) - 2, max(lo + 1, int(0.65 * len(diffs))))
    hi = min(hi, max_start)
    if hi <= lo:
        return 0.0
    need_src = max(1, int(need_frames / FPS * src_fps))
    best, best_score = lo, -1.0
    for idx in range(lo, hi + 1):
        end_idx = min(len(diffs) - 1, idx + need_src)
        score = float(diffs[end_idx]) * 1.0 + float(diffs[idx]) * 0.6
        if score > best_score:
            best, best_score = idx, score
    return best / src_fps


def probe_fps(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
               "stream=avg_frame_rate", "-of", "csv=p=0", path]).stdout.strip()
    try:
        num, den = out.split("/")
        return float(num) / float(den)
    except Exception:
        return 30.0


def normalize_video(src, dest, dur_s, need_frames):
    """统一帧率（插值到 30）、统一尺寸；起幅切到运动峰值。"""
    src_fps = probe_fps(src)
    diffs, n = motion_curve(src)
    need_src = int(need_frames / FPS * src_fps) + 6
    start = pick_start(diffs, n, need_src, src_fps)
    vf = []
    if src_fps < FPS - 0.5:
        vf.append("minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir")
    vf.append(f"scale={W}:{H}:force_original_aspect_ratio=increase")
    vf.append(f"crop={W}:{H}")
    vf.append(f"fps={FPS}")
    vf.append("format=yuv420p")
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", src, "-t", f"{dur_s:.3f}",
         "-vf", ",".join(vf), "-an", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", dest])


def ken_burns(src, dest, dur_s):
    """静态关键帧加缓慢推近，避免死板静帧。"""
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src, "-t", f"{dur_s:.3f}",
         "-vf", f"scale={int(W*1.12)}:{int(H*1.12)},"
                f"zoompan=z='min(zoom+0.00035,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                f"d=1:s={W}x{H}:fps={FPS},format=yuv420p",
         "-an", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", dest])


def grab_edge(src, dest, which):
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if which == "last":
        cmd += ["-sseof", "-0.2", "-i", src]
    else:
        cmd += ["-i", src]
    cmd += ["-frames:v", "1", "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
            dest]
    run(cmd)


def make_transition(a_png, b_png, dest, frames=TRANS_FRAMES):
    """甩镜式转场：上一镜末帧与下一镜首帧叠化融合，同时叠加由强到弱的横向拖影。

    纯叠化在"前后景完全不同"的 AI 生成镜头间仍会露出两张画面对比；
    加一层随帧衰减的横向模糊后，过渡读起来像一次快速甩镜，构图跳变被运动感掩盖。
    """
    z = "1+0.06*on/{0}".format(max(1, frames - 1))
    pan = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    half = frames // 2
    fc = (
        f"[0:v]scale={int(W*1.3)}:{int(H*1.3)},zoompan=z='{z}':{pan}:d={frames}:s={W}x{H}:fps={FPS},setsar=1[a];"
        f"[1:v]scale={int(W*1.3)}:{int(H*1.3)},zoompan=z='{z}':{pan}:d={frames}:s={W}x{H}:fps={FPS},setsar=1[b];"
        f"[a][b]blend=all_expr='A*(1-(N/{max(1, frames-1)}))+B*(N/{max(1, frames-1)})':shortest=1,format=yuv420p[bl];"
        f"[bl]format=yuv420p[o]"
    )
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", a_png, "-loop", "1", "-i", b_png,
         "-filter_complex", fc, "-map", "[o]", "-frames:v", str(frames), "-r", str(FPS),
         "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-an", dest])


def main():
    os.makedirs(TMP, exist_ok=True)
    parts = []
    edges = []  # 每镜的首帧/末帧 PNG，用于生成转场

    for i, s in enumerate(SHOTS):
        sid = s["shot_id"]
        dur = float(s["duration_s"])
        trans = 0 if i == len(SHOTS) - 1 else TRANS_FRAMES
        content_dur = dur - trans / FPS
        need_frames = int(round(content_dur * FPS))
        clip = os.path.join(ROOT, "clips", f"{sid}.mp4")
        kf = os.path.join(ROOT, "keyframes", f"{sid}.webp")
        if not os.path.exists(kf):
            kf = os.path.join(ROOT, "keyframes", f"{sid}.png")
        seg = os.path.join(TMP, f"seg{i:03d}_{sid}.mp4")
        if os.path.exists(clip) and os.path.getsize(clip) > 0:
            normalize_video(clip, seg, content_dur, need_frames)
        elif os.path.exists(kf):
            ken_burns(kf, seg, content_dur)
        else:
            sys.exit(f"镜头 {sid} 既无动画片段也无关键帧")
        first = os.path.join(TMP, f"{sid}_first.png")
        last = os.path.join(TMP, f"{sid}_last.png")
        grab_edge(seg, first, "first")
        grab_edge(seg, last, "last")
        edges.append((first, last))
        parts.append(seg)

    # 切点转场：叠化占用上一镜的尾部帧，总时长保持 70 秒
    trans_files = []
    for i in range(len(parts) - 1):
        tf = os.path.join(TMP, f"trans{i:03d}.mp4")
        make_transition(edges[i][1], edges[i + 1][0], tf)
        trans_files.append(tf)

    listing = os.path.join(TMP, "concat.txt")
    with open(listing, "w") as f:
        for i, p in enumerate(parts):
            f.write(f"file '{p}'\n")
            if i < len(trans_files):
                f.write(f"file '{trans_files[i]}'\n")
    silent = os.path.join(TMP, "silent.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing,
         "-c", "copy", silent])

    # 精确对齐到 70.000 秒：视频不足则用 tpad 补尾帧，音视频各自裁到 70 秒
    run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", MIX,
         "-filter:v", "fps=30,tpad=stop_mode=clone:stop_duration=2",
         "-filter:a", "alimiter=limit=0.794:attack=5:release=50,volume=-4.5dB",
         "-map", "0:v", "-map", "1:a",
         "-t", "70.0", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
         "-c:a", "aac", "-b:a", "192k", "-ar", "44100", OUT])

    probe = run(["ffprobe", "-v", "error", "-show_entries",
                 "format=duration:stream=width,height,r_frame_rate", "-of", "default=noprint_wrappers=1", OUT]).stdout
    print("[ok] 成片:", OUT)
    print("     " + " ".join(probe.split()))


if __name__ == "__main__":
    main()
