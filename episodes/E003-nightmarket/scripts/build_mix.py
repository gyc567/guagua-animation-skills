#!/usr/bin/env python3
"""按 audio_cues.json 混音（调用共享库 tools/lib/audio.py）。

音效计划是数据：episodes/<id>/audio_cues.json
改音效只改 JSON，不用改代码。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(REPO, "tools"))

from lib import audio  # noqa: E402

EPISODE_ID = "E002-forest-draft"


def main():
    shots = json.load(open(os.path.join(ROOT, "shots.json"), encoding="utf-8"))["shots"]
    plan_path = os.path.join(ROOT, "audio_cues.json")
    out = os.path.join(ROOT, "audio", "mix-preview.mp3")
    res = audio.build(ROOT, plan_path, shots, out)

    print("逐镜 RMS 覆盖（dBFS）：")
    for r in res["rows"]:
        print(f"  {r['shot_id']}  {r['rms_db']:>7.1f} dB  {'✅' if r['ok'] else '⚠️  偏弱'}")
    print(f"\n整体 RMS {res['rms_db']} dBFS，峰值 {res['peak']:.3f}")
    print("偏弱镜头：" + (", ".join(res["weak"]) if res["weak"] else "无"))

    audio_json = {
        "episode_id": EPISODE_ID,
        "duration_s": audio.DURATION,
        "mix_path": f"episodes/{os.path.basename(ROOT)}/audio/mix-preview.mp3",
        "plan_path": f"episodes/{os.path.basename(ROOT)}/audio_cues.json",
        "sfx_source": "Mixkit 免费音效库（真实录音，Mixkit Sound Effects Free License）",
        "cue_count": len(res["cues"]),
        "cues": res["cues"],
    }
    with open(os.path.join(ROOT, "audio.json"), "w", encoding="utf-8") as f:
        json.dump(audio_json, f, ensure_ascii=False, indent=2)
    print(f"[ok] 混音完成：{len(res['cues'])} 条 cue（{audio.DURATION} 秒）")


if __name__ == "__main__":
    main()
