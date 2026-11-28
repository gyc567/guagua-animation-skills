#!/usr/bin/env python3
"""合成 E001《放风筝》单集成片。

按 shots.json 的 source_in_s/source_out_s 截取各镜头片段，硬切拼接成 70 秒
9:16 竖屏 MP4，并叠加 audio.json 的混音音轨。

用法：
  python3 build_final.py                 # 用已通过审核的镜头片段（缺镜自动用关键帧兜底）
  python3 build_final.py --preview       # 同上，但输出 final-preview.mp4

输出：final.mp4（成片）或 final-preview.mp4（进度样片）
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # episode 根目录
REPO_ROOT = os.path.dirname(os.path.dirname(ROOT))                # 仓库根
SHOTS = json.load(open(os.path.join(ROOT, "shots.json"), encoding="utf-8"))
PREVIEW = "--preview" in sys.argv

OUT = os.path.join(ROOT, "final-preview.mp4" if PREVIEW else "final.mp4")
MIX = os.path.join(ROOT, "audio", "mix-preview.mp3")
W, H, FPS = 1080, 1920, 30

if not os.path.exists(MIX):
    sys.exit("缺少混音音轨，请先运行: python3 build_mix.py")


def resolve(p):
    """JSON 中的路径为仓库根相对；找不到时回退到 episode 根相对。"""
    for base in (REPO_ROOT, ROOT):
        cand = os.path.join(base, p)
        if os.path.exists(cand):
            return cand
    return os.path.join(REPO_ROOT, p)


def build():
    segs, used_static = [], []
    for s in SHOTS["shots"]:
        sid = s["shot_id"]
        dur = s["duration_s"]
        vp = s.get("video_path")
        if vp and s.get("video_status") == "approved" and os.path.exists(resolve(vp)):
            src = resolve(vp)
            i = s.get("source_in_s") or 0.0
            o = s.get("source_out_s") or dur
            if o - i < dur - 0.05:      # 素材不足则铺到满长
                o = i + dur
            segs.append(("video", sid, src, i, o, dur))
        else:
            ip = s.get("image_path")
            if not ip or not os.path.exists(resolve(ip)):
                sys.exit(f"镜头 {sid} 既无通过的视频也无关键帧，无法合成")
            segs.append(("image", sid, resolve(ip), 0, 0, dur))
            used_static.append(sid)

    if used_static:
        print(f"提示：{len(used_static)} 个镜头尚无通过审核的视频，用静态关键帧兜底 -> "
              f"{', '.join(used_static)}")

    cmd = ["ffmpeg", "-y", "-v", "error"]
    for kind, sid, src, i, o, d in segs:
        if kind == "video":
            cmd += ["-ss", f"{i:.3f}", "-t", f"{d:.3f}", "-i", src]
        else:
            cmd += ["-loop", "1", "-t", f"{d:.3f}", "-i", src]
    cmd += ["-i", MIX]          # 最后一路是混音音轨

    chains = []
    for idx, (kind, sid, src, i, o, d) in enumerate(segs):
        # 关键帧为 1024x1536 (2:3)，成片 1080x1920 (9:16)：等比放大填满后左右各裁 7.8%，
        # 角色均居中，不会切掉主体；避免黑边。
        chains.append(
            f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},setsar=1,fps={FPS},"
            f"trim=duration={d:.3f},setpts=PTS-STARTPTS[v{idx}]")
    concat_in = "".join(f"[v{i}]" for i in range(len(segs)))
    chains.append(f"{concat_in}concat=n={len(segs)}:v=1:a=0[vout]")
    audio_idx = len(segs)

    cmd += ["-filter_complex", ";".join(chains),
            "-map", "[vout]", "-map", f"{audio_idx}:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-shortest", OUT]

    print(f"合成 {len(segs)} 个镜头 -> {OUT}")
    subprocess.run(cmd, check=True)

    info = subprocess.run(["ffprobe", "-v", "error",
                           "-show_entries", "format=duration",
                           "-show_entries", "stream=codec_name,width,height,r_frame_rate",
                           "-of", "default=noprint_wrappers=1", OUT],
                          capture_output=True, text=True, check=True).stdout
    print(f"完成\n{info.strip()}")


if __name__ == "__main__":
    build()
