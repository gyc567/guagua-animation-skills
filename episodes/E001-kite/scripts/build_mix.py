#!/usr/bin/env python3
"""合成 E001《放风筝》音轨（v2：真实素材 + 逐镜卡点 + BGM 闪避 + J-cut）。

相比 v1 的改进：
- 音效来自 Mixkit 免费音效库（真实录音），替代振荡器合成的粗略音效
- 每镜至少一条卡点音效，另有分层的环境底噪（森林/风/河水/夜虫）
- BGM 随音效能量自动闪避，避免盖住关键音效
- 输出后打印"逐镜 RMS 覆盖表"，用数据验证每个镜头都有声音

输出：audio/mix-preview.mp3（44.1kHz 立体声，70.000 秒）
"""
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFX_DIR = os.path.join(ROOT, "audio", "sfx")
MIXKIT_DIR = os.path.join(ROOT, "audio", "sfx_mixkit")
E1 = ROOT  # BGM 就在本集
SR = 44100
DUR = 70.0
N = int(SR * DUR)


def decode(path, loop=False):
    """解码音频为 (n,2) float32。"""
    if not os.path.exists(path):
        raise SystemExit(f"缺少音频素材: {path}")
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-acodec", "pcm_f32le",
         "-ar", str(SR), "-"], capture_output=True).stdout
    arr = np.frombuffer(raw, dtype=np.float32)
    if arr.size % 2:
        arr = arr[:-1]
    arr = arr.reshape(-1, 2)
    return arr


def apply_fades(seg, fade_in=0.0, fade_out=0.0):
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
        reps = int(np.ceil(need / audio.shape[0]))
        audio = np.tile(audio, (reps, 1))[:need]
    else:
        audio = audio[: buf.shape[0] - start]
    if audio.shape[0] == 0:
        return
    seg = audio * (10 ** (gain_db / 20.0))
    seg = apply_fades(seg, fade_in, fade_out)
    buf[start: start + seg.shape[0]] += seg


def rms_db(x):
    v = float(np.sqrt(np.mean(x ** 2))) if x.size else 0.0
    return 20 * np.log10(v) if v > 1e-9 else -99.0


def main():
    shots = json.load(open(os.path.join(ROOT, "shots.json"), encoding="utf-8"))["shots"]
    T = {s["shot_id"]: s["start_s"] for s in shots}
    D = {s["shot_id"]: s["duration_s"] for s in shots}

    sfx_buf = np.zeros((N, 2), dtype=np.float32)
    J_LEAD = 0.22   # J-cut：下一镜的音效先于画面切换进入
    cue_log = []

    def mixkit(name):
        for f in os.listdir(MIXKIT_DIR):
            if f.startswith(name) and f.endswith(".mp3"):
                return os.path.join(MIXKIT_DIR, f)
        raise SystemExit(f"Mixkit 素材缺失: {name}")

    def local(name):
        p = os.path.join(SFX_DIR, f"{name}.mp3")
        if not os.path.exists(p):
            raise SystemExit(f"本地音效缺失: {name}")
        return p

    # ---------- 环境底噪层 ----------
    beds = [
        # (素材, 起点, 时长, 增益dB, 淡入, 淡出, 循环)
        (mixkit("wind-blowing-ambience"), 0.0, 70.0, -21, 2.0, 3.0, True),
        (mixkit("forest-birds-ambience"), 0.0, 26.0, -20, 1.5, 3.0, True),
        (mixkit("morning-birds"), 33.0, 37.0, -21, 2.5, 2.5, True),
        (mixkit("wind-in-the-forest"), 46.0, 24.0, -25, 3.0, 3.0, True),
    ]
    for path, at, dur, db, fi, fo, loop in beds:
        a = decode(path)
        if not loop:
            a = a[: int(dur * SR)]
        place(sfx_buf, a, at, db, fi, fo, loop)
        cue_log.append({"kind": "bed", "name": os.path.basename(path), "at_s": at,
                        "gain_db": db, "duration_s": dur})

    # ---------- 逐镜卡点音效 ----------
    # 胖橘 = 猫叫（kitty meow 系列），翠翠 = 鸟鸣类拟声（Mixkit 无鹦鹉素材），
    # 线轮/风筝的机械声用玻璃质感的 clink/thud 代替。
    def cue(path, at, db, kind="sfx", note=""):
        a = decode(path)
        at_eff = at - J_LEAD if at >= 3.0 else at
        at_eff = max(0.0, at_eff)
        place(sfx_buf, a, at_eff, db)
        cue_log.append({"kind": kind, "name": os.path.basename(path), "at_s": round(at_eff, 2),
                        "gain_db": db, "note": note})

    # S001 风筝线猛地绷直
    cue(mixkit("glasses-clinking"), T["S001"] + 0.2, -14, note="线绷紧的绷声")
    cue(mixkit("dry-leaves-rustling"), T["S001"], -16, note="草叶被风带动")
    cue(mixkit("sweet-kitty-meow"), T["S001"] + 0.9, -17, note="胖橘惊呼")
    # S002 胖橘退半步按轮
    cue(mixkit("footsteps-on-tall-grass"), T["S002"], -10, note="爪垫踩草后退")
    cue(mixkit("heavy-grass-step"), T["S002"] + 1.6, -11, note="后腿陷进草里")
    cue(mixkit("sweet-kitty-meow"), T["S002"] + 1.0, -14, note="胖橘担忧哼")
    # S003 翠翠脚趾勾线轮
    cue(mixkit("glasses-clinking"), T["S003"] + 0.8, -15, note="脚趾扣线轮")
    cue(mixkit("morning-birds"), T["S003"] + 1.2, -18, note="翠翠得意叫")
    # S004 线轮被钩走
    cue(mixkit("wine-glass-clink"), T["S004"] + 0.5, -13, note="线轮脱手")
    cue(mixkit("sweet-kitty-meow"), T["S004"] + 1.4, -17, note="胖橘扑空")
    # S005 蹬地扑飞失败
    cue(mixkit("cinematic-whoosh-fast-transition"), T["S005"], -12, note="蹬地扑飞")
    cue(mixkit("glasses-clinking"), T["S005"] + 0.9, -14, note="线轮卡脚")
    cue(mixkit("morning-birds"), T["S005"] + 1.8, -17, note="翠翠慌张叫")
    # S006 原地乱蹦
    cue(mixkit("footsteps-in-woods-loop"), T["S006"], -14, note="原地乱蹦")
    cue(mixkit("heavy-grass-step"), T["S006"] + 1.5, -14, note="乱蹦踏地")
    # S007 爪尖打滑
    cue(mixkit("footsteps-on-tall-grass"), T["S007"] + 0.4, -14, note="爪尖打滑")
    cue(mixkit("flickering-insect-whoosh"), T["S007"] + 1.2, -16, note="爪子刮过")
    # S008 翠翠斜眼逞强
    cue(mixkit("morning-birds"), T["S008"] + 0.6, -17, note="翠翠斜眼哼")
    cue(mixkit("sweet-kitty-meow"), T["S008"] + 1.6, -18, note="胖橘无奈")
    # S009 胖橘咬线帮忙
    cue(mixkit("sweet-kitty-meow"), T["S009"] + 0.3, -14, note="胖橘咬线")
    cue(mixkit("footsteps-on-tall-grass"), T["S009"] + 1.4, -16, note="凑近的脚步")
    # S010 翠翠扑飞抢线头
    cue(mixkit("cinematic-whoosh-fast-transition"), T["S010"], -10, note="翅膀扑开")
    cue(mixkit("flickering-insect-whoosh"), T["S010"] + 0.8, -13, note="翅尖扫线团")
    # S011 线团滚动
    cue(mixkit("running-through-the-forest"), T["S011"], -13, note="滚动")
    cue(mixkit("dry-leaves-rustling"), T["S011"] + 1.2, -13, note="卷起落叶")
    cue(mixkit("sweet-kitty-meow"), T["S011"] + 2.4, -16, note="胖橘惊呼")
    # S012 抬头看风筝升空
    cue(mixkit("cinematic-whoosh-fast-transition"), T["S012"], -14, note="风筝升空")
    cue(mixkit("morning-birds"), T["S012"] + 1.0, -18, note="希望的一刻")
    # S013 树根下分工
    cue(mixkit("sweet-kitty-meow"), T["S013"] + 0.8, -17, note="胖橘应声")
    cue(mixkit("morning-birds"), T["S013"] + 1.8, -18, note="翠翠回应")
    # S014 胖橘扑跳够线
    cue(mixkit("cinematic-whoosh-fast-transition"), T["S014"], -11, note="腾空")
    cue(mixkit("heavy-grass-step"), T["S014"] + 0.9, -13, note="起跳蹬地")
    # S015 第三次短跳
    cue(mixkit("cinematic-whoosh-fast-transition"), T["S015"], -11, note="再次短跳")
    cue(mixkit("footsteps-on-tall-grass"), T["S015"] + 1.4, -14, note="落地")
    # S016 翠翠拉线被绑
    cue(mixkit("wine-glass-clink"), T["S016"], -12, note="线滑过翅膀根")
    cue(mixkit("cinematic-whoosh-fast-transition"), T["S016"] + 1.2, -13, note="扑飞")
    # S017 线轮弹起套住风筝
    cue(mixkit("glass-break-with-hammer-thud"), T["S017"], -9, note="线轮弹起")
    cue(mixkit("wine-glass-clink"), T["S017"] + 0.5, -12, note="套住风筝")
    # S018 风筝带两人升空
    cue(mixkit("cinematic-whoosh-fast-transition"), T["S018"], -8, note="升空")
    cue(mixkit("sweet-kitty-meow"), T["S018"] + 1.6, -15, note="胖橘惊叫")
    # S019 悬空对视
    cue(mixkit("morning-birds"), T["S019"] + 0.5, -16, note="翠翠轻叫")
    cue(mixkit("sweet-kitty-meow"), T["S019"] + 1.4, -16, note="胖橘回应")
    # S020 鸟群叼线拖走
    cue(mixkit("flock-of-wild-geese"), T["S020"], -9, note="鸟群掠过")
    cue(mixkit("morning-birds"), T["S020"] + 0.6, -13, note="群鸟翅鸣")
    cue(mixkit("sweet-kitty-meow"), T["S020"] + 1.2, -14, note="被拖走的惊叫")

    # ---------- BGM + 闪避 ----------
    bgm_path = os.path.join(E1, "audio", "bgm-xiaokuan.mp3")
    bgm = decode(bgm_path)[:N]
    if bgm.shape[0] < N:
        bgm = np.tile(bgm, (int(np.ceil(N / max(1, bgm.shape[0]))), 1))[:N]
    bgm = bgm * (10 ** (-19.0 / 20.0))

    # 用音效能量包络给 BGM 做闪避
    env = np.abs(sfx_buf).mean(axis=1)
    k = int(0.25 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    peak = env.max() if env.max() > 0 else 1.0
    duck = 1.0 - 0.55 * np.clip(env / (peak + 1e-9), 0, 1)
    bgm = bgm * duck[:, None]

    out = sfx_buf + bgm
    # 母线归一化：先按整体 RMS 目标提升，再受峰值约束；溢出交给成片阶段的限幅器
    peak = np.abs(out).max()
    rms = float(np.sqrt(np.mean(out ** 2))) if out.size else 0.0
    if peak > 1e-6 and rms > 1e-9:
        rms_factor = (10 ** (-21.5 / 20.0)) / rms          # 目标 -24 dBFS
        peak_factor = 0.99 / peak
        out = out * min(rms_factor, peak_factor)

    pcm = out.astype(np.float32).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                    "-i", "-", "-c:a", "libmp3lame", "-b:a", "192k",
                    os.path.join(ROOT, "audio", "mix-preview.mp3")],
                   input=pcm, check=True)

    # ---------- 逐镜覆盖验证 ----------
    print("逐镜 RMS 覆盖（dBFS）：")
    weak = []
    for s in shots:
        sid = s["shot_id"]
        seg = out[int(T[sid] * SR): int((T[sid] + D[sid]) * SR)]
        r = rms_db(seg)
        mark = "✅" if r > -34 else "⚠️  偏弱"
        if r <= -34:
            weak.append(sid)
        print(f"  {sid}  {T[sid]:>5.1f}s  {r:>7.1f} dB  {mark}")
    print(f"\n整体 RMS {rms_db(out):.1f} dBFS，峰值 {np.abs(out).max():.3f}")
    print("偏弱镜头：" + (", ".join(weak) if weak else "无"))

    audio_json = {
        "episode_id": "E001-kite-draft",
        "duration_s": DUR,
        "mix_path": "episodes/E001-kite/audio/mix-preview.mp3",
        "bgm_source": "episodes/E001-kite/audio/bgm-xiaokuan.mp3（复用，-19dB，随音效闪避）",
        "cue_count": len(cue_log),
        "cues": cue_log,
    }
    with open(os.path.join(ROOT, "audio.json"), "w", encoding="utf-8") as f:
        json.dump(audio_json, f, ensure_ascii=False, indent=2)
    print(f"[ok] 混音完成：{len(cue_log)} 条 cue（{DUR} 秒）")


if __name__ == "__main__":
    main()
