"""音效排布与混音（真实素材 + 逐镜卡点 + 环境底噪 + BGM 闪避 + J-cut）。

音效计划是**数据**（每集 audio_cues.json），按镜号与相对偏移描述，
这样分镜时长调整后 cue 会自动跟随，不需要改代码。

计划格式：
{
  "sources": {"mixkit": "audio/sfx_mixkit", "local": "audio/sfx"},
  "bgm": {"path": "audio/bgm-xiaokuan.mp3", "gain_db": -19},
  "j_cut_s": 0.22,
  "beds": [{"name": "...", "from_s": 0, "to_s": 70, "gain_db": -21,
            "fade_in_s": 2, "fade_out_s": 3, "loop": true, "source": "mixkit"}],
  "cues":  [{"name": "...", "shot": "S001", "offset_s": 0.2, "gain_db": -14,
             "source": "mixkit", "note": "线绷紧"}]
}
"""
import json
import os
import subprocess

import numpy as np

SR = 44100
DURATION = 70.0


def decode(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"缺少音频素材: {path}")
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-acodec", "pcm_f32le",
         "-ar", str(SR), "-"], capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.float32)
    if a.size % 2:
        a = a[:-1]
    return a.reshape(-1, 2)


def _fade(seg, fade_in=0.0, fade_out=0.0):
    n = seg.shape[0]
    if fade_in > 0 and n:
        k = min(int(fade_in * SR), n)
        if k > 1:
            seg[:k] *= np.linspace(0, 1, k)[:, None]
    if fade_out > 0 and n:
        k = min(int(fade_out * SR), n)
        if k > 1:
            seg[-k:] *= np.linspace(1, 0, k)[:, None]
    return seg


def place(buf, audio, at, gain_db=0.0, fade_in=0.0, fade_out=0.0, loop=False):
    start = int(at * SR)
    if start >= buf.shape[0]:
        return
    if loop:
        need = buf.shape[0] - start
        if audio.shape[0] == 0:
            return
        audio = np.tile(audio, (int(np.ceil(need / audio.shape[0])), 1))[:need]
    else:
        audio = audio[: buf.shape[0] - start]
    if audio.shape[0] == 0:
        return
    seg = audio * (10 ** (gain_db / 20.0))
    buf[start: start + seg.shape[0]] += _fade(seg, fade_in, fade_out)


def resolve_source(root, plan, name, source):
    """source 可以是 sources 里的键，也可以直接是相对目录路径（便于跨集复用音效）。"""
    src_dir = plan.get("sources", {}).get(source, source)
    d = os.path.join(root, src_dir)
    if not os.path.isdir(d):
        raise FileNotFoundError(f"音效目录不存在: {d}")
    for f in sorted(os.listdir(d)):
        if f.startswith(name) and f.endswith(".mp3"):
            return os.path.join(d, f)
    raise FileNotFoundError(f"音效素材缺失: {name}（{src_dir}）")



def _resolve_bgm(root, path):
    """BGM 路径解析：本集 → 兄弟集 → 仓库内搜索。"""
    if os.path.isabs(path) and os.path.exists(path):
        return path
    cand = os.path.join(root, path)
    if os.path.exists(cand):
        return cand
    base = os.path.basename(path)
    episodes_dir = os.path.dirname(root)
    if os.path.isdir(episodes_dir):
        for ep in sorted(os.listdir(episodes_dir)):
            c = os.path.join(episodes_dir, ep, "audio", base)
            if os.path.exists(c):
                return c
    repo = os.path.dirname(episodes_dir)
    for dirpath, dirnames, filenames in os.walk(repo):
        if "audio" in dirpath and base in filenames:
            return os.path.join(dirpath, base)
    raise FileNotFoundError(f"找不到 BGM: {path}")


def build(root, plan_path, shots, out_path, duration=DURATION, rms_threshold=-34.0):
    """按计划混音，返回覆盖表与 cue 落位。"""
    plan = json.load(open(plan_path, encoding="utf-8"))
    T = {s["shot_id"]: float(s["start_s"]) for s in shots}
    j_lead = float(plan.get("j_cut_s", 0))
    n = int(SR * duration)
    sfx_buf = np.zeros((n, 2), dtype=np.float32)
    log = []

    for b in plan.get("beds", []):
        path = resolve_source(root, plan, b["name"], b.get("source", "mixkit"))
        a = decode(path)
        dur = float(b.get("to_s", duration)) - float(b.get("from_s", 0))
        if not b.get("loop", False):
            a = a[: int(dur * SR)]
        place(sfx_buf, a, float(b.get("from_s", 0)), float(b.get("gain_db", -20)),
              float(b.get("fade_in_s", 0)), float(b.get("fade_out_s", 0)), bool(b.get("loop", False)))
        log.append({"kind": "bed", "name": b["name"], "at_s": b.get("from_s", 0),
                    "gain_db": b.get("gain_db"), "duration_s": dur})

    for c in plan.get("cues", []):
        path = resolve_source(root, plan, c["name"], c.get("source", "mixkit"))
        a = decode(path)
        base = T.get(c["shot"], 0.0) + float(c.get("offset_s", 0.0))
        at = max(0.0, base - j_lead) if base >= 4.0 else base
        place(sfx_buf, a, at, float(c.get("gain_db", -15)))
        log.append({"kind": "sfx", "name": c["name"], "shot": c.get("shot"),
                    "at_s": round(at, 2), "gain_db": c.get("gain_db"), "note": c.get("note", "")})

    # BGM + 闪避
    bgm_info = plan.get("bgm")
    bgm_buf = np.zeros((n, 2), dtype=np.float32)
    if bgm_info:
        bp = _resolve_bgm(root, bgm_info["path"])
        b = decode(bp)[:n]
        if b.shape[0] < n:
            b = np.tile(b, (int(np.ceil(n / max(1, b.shape[0]))), 1))[:n]
        bgm_buf = b * (10 ** (float(bgm_info.get("gain_db", -19)) / 20.0))
        env = np.abs(sfx_buf).mean(axis=1)
        k = int(0.25 * SR)
        env = np.convolve(env, np.ones(k) / k, mode="same")
        peak = env.max() if env.max() > 0 else 1.0
        bgm_buf = bgm_buf * (1.0 - 0.55 * np.clip(env / (peak + 1e-9), 0, 1))[:, None]

    out = sfx_buf + bgm_buf
    peak = np.abs(out).max()
    rms = float(np.sqrt(np.mean(out ** 2))) if out.size else 0.0
    if peak > 1e-6 and rms > 1e-9:
        out = out * min((10 ** (-21.5 / 20.0)) / rms, 0.99 / peak)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                    "-i", "-", "-c:a", "libmp3lame", "-b:a", "192k", out_path],
                   input=out.astype(np.float32).tobytes(), check=True)

    rows = []
    weak = []
    for s in shots:
        st = int(T[s["shot_id"]] * SR)
        en = int((T[s["shot_id"]] + float(s["duration_s"])) * SR)
        seg = out[st:en]
        v = float(np.sqrt(np.mean(seg ** 2))) if seg.size else 0.0
        r = 20 * np.log10(v) if v > 1e-9 else -99.0
        ok = r > rms_threshold
        if not ok:
            weak.append(s["shot_id"])
        rows.append({"shot_id": s["shot_id"], "rms_db": round(r, 1), "ok": ok})
    return {"rows": rows, "weak": weak, "cues": log, "peak": float(np.abs(out).max()),
            "rms_db": round(20 * np.log10(float(np.sqrt(np.mean(out ** 2)))), 1)}
