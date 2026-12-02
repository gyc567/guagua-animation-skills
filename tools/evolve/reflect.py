"""生成之后把亲眼看到的结果写回账本。

没写回来的失败，下次 lint 当没发生过。
9B 视觉的「可疑」不算亲眼看到，不能进 active。
"""
import hashlib
import os
import subprocess
import time

import numpy as np

from evolve import ledger, lint


def prompt_hash(text):
    norm = " ".join((text or "").lower().split())
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


def motion_mean(path):
    """帧间灰度差均值。蒸馏模型的近似静帧通常 < 3。"""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=64:64",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True).stdout
    n = len(raw) // 4096
    if n < 2:
        return 0.0
    frames = np.frombuffer(raw[: n * 4096], dtype=np.uint8).reshape(n, 64, 64).astype("float32")
    return float(np.abs(np.diff(frames, axis=0)).mean())


def _blocked_path(root):
    return os.path.join(root, "blocked_prompts.json")


def block_prompt(root, shot_id, prompt, reason):
    import json
    path = _blocked_path(root)
    data = {}
    if os.path.exists(path):
        try:
            data = json.load(open(path, encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
    data[prompt_hash(prompt)] = {"shot": shot_id, "reason": reason, "at": time.strftime("%Y-%m-%d")}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def observe_clip(root, shot_id, clip, prompt, stage="anim", min_motion=3.0, cost=0):
    """量动作。低于阈值就记一次失败，并把这段提示词拉黑，下次 lint 直接挡。

    不删成片。静帧镜本来就该走 Ken Burns，不该为了「再抽一次」重烧时间。
    """
    motion = motion_mean(clip)
    if motion >= min_motion:
        lint.record_outcome(root, shot_id, stage, "passed", seen=f"动作均值 {motion:.2f}", cost=cost)
        return {"motion": motion, "result": "passed"}
    seen = f"帧间差异均值 {motion:.2f}，低于 {min_motion}。提示词要求的动作没有发生。"
    lint.record_outcome(root, shot_id, stage, "failed", cause="motion", seen=seen, cost=cost, prompt=prompt)
    block_prompt(root, shot_id, prompt, seen)
    ledger.add(
        scope="prompt",
        title=f"{shot_id} 图生视频动作没有发生",
        evidence=seen + f" 文件 {clip}",
        cause="提示词描述的变化在首帧里已经完成，或动词太虚，模型只会微动",
        avoid="不要用同一段提示词再抽。先看首帧：变化已经发生就改提示词，只写画面里还能动的东西",
        do="改提示词或把这镜降级成静态运镜。参数（cfg/lora）救不了首帧里已经结束的状态",
        rule="Q05",
        status="candidate",
        cause_tag="motion",
    )
    return {"motion": motion, "result": "failed", "seen": seen}


def capture_error(root, shot_id, stage, exc, prompt=""):
    """工具报错原文进账本。同一句报错下次生成前会被印出来。"""
    text = str(exc).strip().replace("\n", " ")[:400]
    lint.record_outcome(root, shot_id, stage, "failed", cause="tool", seen=text, prompt=prompt)
    known = ledger.has_failure("param", text[:80]) or ledger.has_failure("asset", text[:80])
    if known:
        return {"known": known["id"], "do": known.get("do", ""), "seen": text}
    ledger.add(
        scope="param",
        title=f"{shot_id} {stage} 工具报错",
        evidence=text,
        cause="运行时错误，原文见 evidence",
        avoid="不要原样再提交。先对上账本里的做法",
        do="把报错里的权重名、尺寸、参数改掉再跑",
        rule=None,
        status="candidate",
        cause_tag="tool",
    )
    return {"known": None, "seen": text}
