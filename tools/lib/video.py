"""镜头素材规范化与成片合成（自然过渡版）。

核心处理（全部本地，0 积分）：
- 帧率统一：素材 24fps → 30fps 用 minterpolate 插值，不用帧复制
- 尺寸统一：各镜分辨率不一致时先统一再缩放裁切
- 切在动作上：按帧间差算运动能量曲线，起幅与落幅落在动作峰值
- 静态兜底镜加 Ken Burns 推近，避免死板静帧
- 每切点 6–8 帧叠化，把镜头间构图跳变摊薄
- 精确对齐总时长（tpad 补齐 + -t 锁定）
"""
import json
import os
import subprocess

import numpy as np

W, H, FPS = 1080, 1920, 30
TRANS_FRAMES = 8
BIG_FLIP = 30.0   # 帧差超过此值视为生硬（与 qc 阈值一致）


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg 失败:\n{p.stderr[-1500:]}")
    return p.stdout


def probe_fps(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
               "stream=avg_frame_rate", "-of", "csv=p=0", path]).strip()
    try:
        num, den = out.split("/")
        return float(num) / float(den)
    except Exception:
        return 30.0


def motion_curve(path, max_frames=120):
    """相邻帧平均差 → 运动能量曲线。"""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=64:64", "-frames:v", str(max_frames),
         "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    n = len(raw) // 4096
    if n < 3:
        return None, n
    frames = np.frombuffer(raw[: n * 4096], dtype=np.uint8).reshape(n, 64, 64).astype(np.float32)
    return np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2)), n


def pick_start(diffs, n_frames, need_frames, src_fps):
    """起幅落在运动能量高、且落幅处同样在运动的位置（进出都切在动作上）。"""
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
        score = float(diffs[end_idx]) + float(diffs[idx]) * 0.6
        if score > best_score:
            best, best_score = idx, score
    return best / src_fps


def normalize_video(src, dest, dur_s, need_frames, min_motion=3.0):
    """规范化片段：统一帧率与尺寸。

    低动作镜（本地蒸馏模型常见：画面几乎不动）会自动补一层缓慢推镜，
    避免"像静帧"；动作足够的镜头保持原样。
    """
    src_fps = probe_fps(src)
    diffs, n = motion_curve(src)
    need_src = int(need_frames / FPS * src_fps) + 6
    start = pick_start(diffs, n, need_src, src_fps)
    motion = float(diffs.mean()) if diffs is not None and len(diffs) else 99.0
    vf = []
    if src_fps < FPS - 0.5:
        vf.append("minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir")
    vf += [f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}"]
    if motion < min_motion:
        # 低动作：加缓慢推镜（zoompan），让画面"在动"
        z = 1.0 + 0.05 * min(1.0, dur_s / max(1.0, dur_s))
        vf.append(f"scale={int(W*1.08)}:{int(H*1.08)},"
                  f"zoompan=z='min(zoom+0.00028,1.06)':x='iw/2-(iw/zoom/2)':"
                  f"y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}")
    vf += [f"fps={FPS}", "format=yuv420p"]
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", src, "-t", f"{dur_s:.3f}",
         "-vf", ",".join(vf), "-an", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", dest])


def ken_burns(src, dest, dur_s):
    """静态关键帧加缓慢推近。"""
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src, "-t", f"{dur_s:.3f}",
         "-vf", f"scale={int(W*1.12)}:{int(H*1.12)},"
                f"zoompan=z='min(zoom+0.00035,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                f"d=1:s={W}x{H}:fps={FPS},format=yuv420p",
         "-an", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", dest])


def grab_edge(src, dest, which):
    cmd = ["ffmpeg", "-v", "error", "-y"]
    cmd += ["-sseof", "-0.2", "-i", src] if which == "last" else ["-i", src]
    cmd += ["-frames:v", "1", "-vf",
            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", dest]
    run(cmd)


def make_transition(a_png, b_png, dest, frames=TRANS_FRAMES):
    """带推镜的叠化：掩盖相邻镜的构图跳变。段内不要加模糊（会制造新跳变）。"""
    z = "1+0.06*on/{0}".format(max(1, frames - 1))
    pan = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    fc = (
        f"[0:v]scale={int(W*1.3)}:{int(H*1.3)},zoompan=z='{z}':{pan}:d={frames}:s={W}x{H}:fps={FPS},setsar=1[a];"
        f"[1:v]scale={int(W*1.3)}:{int(H*1.3)},zoompan=z='{z}':{pan}:d={frames}:s={W}x{H}:fps={FPS},setsar=1[b];"
        f"[a][b]blend=all_expr='A*(1-(N/{max(1, frames-1)}))+B*(N/{max(1, frames-1)})':shortest=1,format=yuv420p[o]"
    )
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", a_png, "-loop", "1", "-i", b_png,
         "-filter_complex", fc, "-map", "[o]", "-frames:v", str(frames), "-r", str(FPS),
         "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-an", dest])


def assemble(shots, sources, out_path, mix_path, tmp_dir, expect_duration=None,
             trans_frames=TRANS_FRAMES, audio_limit="alimiter=limit=0.794:attack=5:release=50,volume=-4.5dB"):
    """合成成片。

    sources: {shot_id: (path, is_video)}，路径为真实文件
    """
    os.makedirs(tmp_dir, exist_ok=True)
    parts, edges = [], []
    for i, s in enumerate(shots):
        sid = s["shot_id"]
        dur = float(s["duration_s"])
        trans = 0 if i == len(shots) - 1 else trans_frames
        content_dur = dur - trans / FPS
        need_frames = int(round(content_dur * FPS))
        path, is_video = sources[sid]
        seg = os.path.join(tmp_dir, f"seg{i:03d}_{sid}.mp4")
        if is_video:
            normalize_video(path, seg, content_dur, need_frames)
        else:
            ken_burns(path, seg, content_dur)
        first = os.path.join(tmp_dir, f"{sid}_first.png")
        last = os.path.join(tmp_dir, f"{sid}_last.png")
        grab_edge(seg, first, "first")
        grab_edge(seg, last, "last")
        edges.append((first, last))
        parts.append(seg)

    trans_files = []
    for i in range(len(parts) - 1):
        tf = os.path.join(tmp_dir, f"trans{i:03d}.mp4")
        make_transition(edges[i][1], edges[i + 1][0], tf, trans_frames)
        trans_files.append(tf)

    listing = os.path.join(tmp_dir, "concat.txt")
    with open(listing, "w") as f:
        for i, p in enumerate(parts):
            f.write(f"file '{p}'\n")
            if i < len(trans_files):
                f.write(f"file '{trans_files[i]}'\n")
    silent = os.path.join(tmp_dir, "silent.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", silent])

    target = expect_duration or sum(float(s["duration_s"]) for s in shots)
    run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", mix_path,
         "-filter:v", "fps=30,tpad=stop_mode=clone:stop_duration=2",
         "-filter:a", audio_limit, "-map", "0:v", "-map", "1:a",
         "-t", f"{target:.3f}", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
         "-c:a", "aac", "-b:a", "192k", "-ar", "44100", out_path])
    return out_path
