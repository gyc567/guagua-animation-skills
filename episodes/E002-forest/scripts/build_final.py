#!/usr/bin/env python3
"""合成 E002《森林大逃亡》单集成片。

按 shots.json 的时长逐镜取片：有通过审核的动画片段就用视频，
否则用对应关键帧做静态兜底，统一缩放到 1080x1920 / 30fps 后硬切拼接，
最后叠加 audio/mix-preview.mp3 音轨。

输出：final.mp4（成片）
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = json.load(open(os.path.join(ROOT, "shots.json"), encoding="utf-8"))
MIX = os.path.join(ROOT, "audio", "mix-preview.mp3")
OUT = os.path.join(ROOT, "final.mp4")
W, H, FPS = 1080, 1920, 30


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"ffmpeg 失败:\n{p.stderr[-2000:]}")


def main():
    segs, static = [], []
    for s in SHOTS["shots"]:
        sid = s["shot_id"]
        d = s["duration_s"]
        clip = os.path.join(ROOT, "clips", f"{sid}.mp4")
        kf = os.path.join(ROOT, "keyframes", f"{sid}.png")
        if os.path.exists(clip) and os.path.getsize(clip) > 0:
            segs.append(("video", sid, clip, d))
        elif os.path.exists(kf):
            segs.append(("image", sid, kf, d))
            static.append(sid)
        else:
            sys.exit(f"镜头 {sid} 既无动画片段也无关键帧，无法合成")

    tmp = os.path.join(ROOT, "xyq_output", "segments")
    os.makedirs(tmp, exist_ok=True)
    parts = []
    for i, (kind, sid, src, d) in enumerate(segs):
        out = os.path.join(tmp, f"seg{i:03d}_{sid}.mp4")
        if kind == "video":
            run(["ffmpeg", "-v", "error", "-y", "-i", src, "-t", str(d),
                 "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                 "-r", str(FPS), "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                 "-pix_fmt", "yuv420p", "-an", out])
        else:
            run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src, "-t", str(d),
                 "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                 "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                 "-pix_fmt", "yuv420p", "-an", out])
        parts.append(out)

    listing = os.path.join(tmp, "concat.txt")
    with open(listing, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    silent = os.path.join(tmp, "silent.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing,
         "-c", "copy", silent])

    run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", MIX,
         "-filter:a", "alimiter=limit=0.794:attack=5:release=50,volume=-4.5dB",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", OUT])

    meta = run_probe(OUT)
    print(f"[ok] 成片: {OUT}")
    print(f"     镜头 {len(segs)} 个，其中静态兜底 {len(static)} 镜: {', '.join(static) or '无'}")
    print(f"     {meta}")


def run_probe(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=width,height,r_frame_rate",
                        "-of", "default=noprint_wrappers=1", path],
                       capture_output=True, text=True)
    return " ".join(p.stdout.split())


if __name__ == "__main__":
    main()
