#!/usr/bin/env python3
"""按 audio.json 渲染 70 秒混音音轨（E001《放风筝》）。

用法：python3 build_mix.py [输出路径]
依赖：ffmpeg / ffprobe（已在本机验证）
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # episode 根目录
REPO_ROOT = os.path.dirname(os.path.dirname(ROOT))                # 仓库根
AUDIO_JSON = os.path.join(ROOT, "audio.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "audio", "mix-preview.mp3")
TOTAL = 70.0
MASTER = "2.6"          # 混音总线提升
LIMIT = "0.95"         # 限幅器上限，避免削波

cues = json.load(open(AUDIO_JSON, encoding="utf-8"))["cues"]
n = len(cues)

cmd = ["ffmpeg", "-y", "-v", "error"]
for c in cues:
    path = c["path"]
    if not os.path.isabs(path):
        # JSON 路径为仓库根相对，兼容 episode 根相对
        for base in (REPO_ROOT, ROOT):
            cand = os.path.join(base, path)
            if os.path.exists(cand):
                path = cand
                break
        else:
            path = os.path.join(ROOT, os.path.basename(path))
    if not os.path.exists(path):
        sys.exit(f"缺少音频素材: {path}")
    cmd += ["-i", path]

parts = []
for i, c in enumerate(cues):
    delay = int(round(c["start_s"] * 1000))
    d = c["duration_s"]
    fi = c.get("fade_in_s", 0)
    fo = c.get("fade_out_s", 0)
    chain = f"[{i}:a]atrim=0:{d:.3f},asetpts=PTS-STARTPTS"
    if fi > 0:
        chain += f",afade=t=in:st=0:d={min(fi, d / 2):.3f}"
    if fo > 0:
        chain += f",afade=t=out:st={max(0, d - fo):.3f}:d={min(fo, d / 2):.3f}"
    chain += f",volume={c['gain_db']}dB,adelay={delay}|{delay},apad,atrim=0:{TOTAL:.0f}[a{i}]"
    parts.append(chain)

mix = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(n))
mix += f"amix=inputs={n}:normalize=0:duration=longest"
mix += f",alimiter=limit={LIMIT},volume={MASTER}[out]"

cmd += [
    "-filter_complex", mix,
    "-map", "[out]",
    "-ar", "44100", "-ac", "2", "-t", str(TOTAL),
    OUT,
]

if OUT.endswith(".mp3"):
    cmd += ["-c:a", "libmp3lame", "-b:a", "192k"]

print("渲染混音:", OUT)
subprocess.run(cmd, check=True)
dur = subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", OUT],
    capture_output=True, text=True, check=True,
).stdout.strip()
print(f"完成，时长 {dur}s")
