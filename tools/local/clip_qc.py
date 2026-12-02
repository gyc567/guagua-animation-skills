"""视频片段视觉预筛（本地视觉模型，0 积分）。

片段是视频，没法直接喂给视觉模型 → 每镜抽 3 帧（首/中/尾），逐帧跑同一套检查项，
任一帧命中问题就把整镜标为可疑。生成本地片段时特别有用：扩散模型经常给猫加
橙色翅膀状结构，逐帧看才能抓到。

用法：
  python3 tools/local/clip_qc.py --episode E003-nightmarket
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import board  # noqa: E402
from local import vlm_review  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from evolve import ledger  # noqa: E402


def extract_frames(clip, out_dir, count=3):
    os.makedirs(out_dir, exist_ok=True)
    dur = 0.0
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", clip], capture_output=True, text=True)
    try:
        dur = float(p.stdout.strip())
    except ValueError:
        dur = 0.0
    times = [0.1, max(0.1, dur / 2), max(0.2, dur - 0.2)] if dur > 0 else [0.1, 0.2, 0.3]
    paths = []
    for i, t in enumerate(times[:count]):
        out = os.path.join(out_dir, f"f{i}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", clip,
                        "-frames:v", "1", "-vf", "scale=720:1280", out], check=True)
        if os.path.exists(out):
            paths.append(out)
    return paths


def screen_episode(episode_root, cast_map, clips_dir="clips", frames=3, model=None, log=print):
    shots = json.load(open(os.path.join(episode_root, "shots.json"), encoding="utf-8"))["shots"]
    tmp = os.path.join(episode_root, "xyq_output", "clipqc")
    rows_all = []
    for s in shots:
        sid = s["shot_id"]
        clip = os.path.join(episode_root, clips_dir, f"{sid}.mp4")
        if not os.path.exists(clip):
            continue
        keys = [c for c in cast_map.get(sid, []) if c in vlm_review.CHECKS]
        if not keys:
            continue
        imgs = extract_frames(clip, os.path.join(tmp, sid), frames)
        frame_rows = []
        for img in imgs:
            frame_rows.append({"frame": os.path.basename(img),
                               "rows": vlm_review.review_shot(img, keys, model=model)})
        bad = [(f["frame"], r["id"], r.get("answer", "")) for f in frame_rows for r in f["rows"]
               if not r["ok"]]
        ok = not bad
        rows_all.append({"shot_id": sid, "ok": ok, "frames": frame_rows, "issues": bad})
        log(f"[clipqc] {sid} {'✅' if ok else '⚠️ ' + str(bad)}")
    suspect = [r["shot_id"] for r in rows_all if not r["ok"]]
    # 闭环：质检失败自动写回经验账本（去重），下次机检能提前拦
    for r in rows_all:
        if r["ok"]:
            continue
        detail = "; ".join(f"{i[1]}={i[2]!r}" for i in r["issues"][:4])
        # 9B 预筛不是人眼。写成 candidate，不能进 active，否则误报会变成铁律（L014–L016）。
        ledger.add(scope="qc",
                   title=f"{r['shot_id']} 片段质检可疑：{r['issues'][0][1] if r['issues'] else ''}",
                   evidence=f"clip_qc {r['shot_id']}: {detail}"[:300],
                   cause="本地视觉预筛命中，尚未人眼确认",
                   avoid="不要按这条直接重抽",
                   do="人眼看帧。确认是真问题再改提示词或重做；确认是误报就忽略",
                   rule="Q03",
                   status="candidate")
    report = {"clips": rows_all, "suspect": suspect, "pass": not suspect,
              "policy": "逐帧预筛：任一帧命中即标可疑，最终由人工裁决"}
    out = os.path.join(episode_root, "clip-review-report.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--frames", type=int, default=3)
    a = ap.parse_args()
    repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    root = os.path.join(repo, "episodes", a.episode)
    if not os.path.isdir(root):
        sys.exit(f"集不存在: {root}")
    cast_map = board.cast_from_prompts(root)
    rep = screen_episode(root, cast_map, frames=a.frames)
    print(f"\n[clipqc] 可疑镜头 {len(rep['suspect'])} 个：{rep['suspect'] or '无'}")
    print(f"[clipqc] 报告：{os.path.join(root, 'clip-review-report.json')}")


if __name__ == "__main__":
    main()
