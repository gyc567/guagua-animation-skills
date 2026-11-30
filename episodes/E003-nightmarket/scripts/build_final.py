#!/usr/bin/env python3
"""合成单集成片（调用共享库 tools/lib/video.py）。

自然过渡策略：切在动作上 + 短叠化 + J-cut + 静态镜 Ken Burns + 帧率/尺寸统一。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(REPO, "tools"))

from lib import video  # noqa: E402

OUT_NAME = "final.mp4"
KEYFRAME_EXT = (".png", ".webp")


def resolve(p):
    for base in (REPO, ROOT):
        cand = os.path.join(base, p) if not os.path.isabs(p) else p
        if os.path.exists(cand):
            return cand
    return p


def main():
    shots = json.load(open(os.path.join(ROOT, "shots.json"), encoding="utf-8"))["shots"]
    sources = {}
    static = []
    for s in shots:
        sid = s["shot_id"]
        vp = s.get("video_path")
        ip = s.get("image_path")
        clip = resolve(vp) if vp else None
        if clip and os.path.exists(clip):
            sources[sid] = (clip, True)
            continue
        kf = None
        if ip:
            for ext in KEYFRAME_EXT:
                cand = resolve(os.path.splitext(ip)[0] + ext)
                if os.path.exists(cand):
                    kf = cand
                    break
        if not kf:
            raise SystemExit(f"镜头 {sid} 既无动画片段也无关键帧，无法合成")
        sources[sid] = (kf, False)
        static.append(sid)

    out = os.path.join(ROOT, OUT_NAME)
    mix = os.path.join(ROOT, "audio", "mix-preview.mp3")
    tmp = os.path.join(ROOT, "xyq_output", "segments")
    total = sum(float(s["duration_s"]) for s in shots)
    video.assemble(shots, sources, out, mix, tmp, expect_duration=total)
    print(f"[ok] 成片: {out}")
    print(f"     镜头 {len(shots)} 个，其中静态兜底 {len(static)} 镜: {', '.join(static) or '无'}")


if __name__ == "__main__":
    main()
