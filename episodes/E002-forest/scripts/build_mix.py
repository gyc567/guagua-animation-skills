#!/usr/bin/env python3
"""合成 E002《森林大逃亡》音轨（v2：真实素材 + 逐镜卡点 + BGM 闪避）。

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
E1 = os.path.join(os.path.dirname(ROOT), "E001-kite")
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
        (mixkit("forest-birds-ambience"), 0.0, 15.0, -17, 1.0, 2.0, True),
        (mixkit("little-birds-singing-in-the-trees"), 0.0, 12.0, -24, 0.5, 2.0, False),
        (mixkit("wind-blowing-ambience"), 8.0, 62.0, -22, 3.0, 4.0, True),
        (mixkit("wolves-at-scary-forest"), 9.5, 6.0, -17, 1.0, 1.5, False),
        (mixkit("birds-chirping-near-the-river"), 24.0, 15.0, -18, 2.0, 3.0, True),
        (mixkit("river-water-flow-and-surroundings"), 26.0, 14.0, -20, 2.0, 2.0, True),
        (mixkit("wind-in-the-forest"), 44.0, 26.0, -26, 3.0, 3.0, True),
        (mixkit("night-forest-with-insects"), 60.0, 10.0, -18, 2.5, 1.5, True),
    ]
    for path, at, dur, db, fi, fo, loop in beds:
        a = decode(path)
        if not loop:
            a = a[: int(dur * SR)]
        place(sfx_buf, a, at, db, fi, fo, loop)
        cue_log.append({"kind": "bed", "name": os.path.basename(path), "at_s": at,
                        "gain_db": db, "duration_s": dur})

    # ---------- 逐镜卡点音效 ----------
    J_LEAD = 0.22   # J-cut：下一镜的音效先于画面切换进入，掩盖切点跳变

    def cue(path, at, db, kind="sfx", note=""):
        a = decode(path)
        # 首个切点之前的音效不提前，其余整体提前 J_LEAD 形成声音先行
        at_eff = at - J_LEAD if at >= 4.0 else at
        at_eff = max(0.0, at_eff)
        place(sfx_buf, a, at_eff, db)
        cue_log.append({"kind": kind, "name": os.path.basename(path), "at_s": round(max(0.0, at - J_LEAD) if at >= 4.0 else at, 2),
                        "gain_db": db, "note": note})

    # S001 摔进落叶堆
    cue(mixkit("dry-leaves-rustling"), T["S001"], -12, note="摔进落叶堆")
    cue(mixkit("cartoon-kitty-begging-meow"), T["S001"] + 0.6, -15, note="胖橘惊叫")
    cue(mixkit("sweet-kitty-meow"), T["S001"] + 1.6, -18, note="胖橘闷叫")
    # S002 迷路转圈
    cue(mixkit("footsteps-on-tall-grass"), T["S002"], -14, note="胖橘原地转圈踩草")
    cue(mixkit("cartoon-kitty-begging-meow"), T["S002"] + 1.6, -13, note="翠翠困惑叫")
    cue(mixkit("dry-leaves-rustling"), T["S002"] + 0.8, -17, note="转圈扫叶")
    # S003 翠翠撞树摔落
    cue(mixkit("flickering-insect-whoosh"), T["S003"] + 0.3, -8, note="翅膀扑腾")
    cue(mixkit("dry-leaves-rustling"), T["S003"] + 1.4, -12, note="摔回落叶")
    cue(mixkit("heavy-grass-step"), T["S003"] + 1.2, -15, note="落地闷响")
    # S004 狼出场
    cue(mixkit("aggressive-beast-roar"), T["S004"] + 0.4, -12, note="狼低吼")
    cue(mixkit("wolf-howling"), T["S004"] + 1.4, -10, note="狼嚎")
    # S005 炸毛开跑
    cue(mixkit("dry-leaves-rustling"), T["S005"], -14, note="炸毛起步")
    cue(mixkit("footsteps-on-tall-grass"), T["S005"] + 0.5, -16, note="起跑")
    # S006 追逐钻倒木
    cue(mixkit("running-through-the-forest"), T["S006"], -8, note="全力奔跑")
    cue(mixkit("footsteps-in-the-forest-ground"), T["S006"] + 1.8, -12, note="脚步")
    cue(mixkit("aggressive-beast-roar"), T["S006"] + 2.4, -14, note="身后狼吼")
    cue(mixkit("dry-leaves-rustling"), T["S006"] + 3.0, -12, note="钻缝掀叶")
    # S007 尾巴扫树 + 冰凌脱落
    cue(mixkit("running-through-the-forest"), T["S007"], -6, note="急转奔跑")
    cue(mixkit("footsteps-in-woods-loop"), T["S007"] + 1.2, -9, note="脚步")
    cue(mixkit("dry-leaves-rustling"), T["S007"] + 2.2, -6, note="尾巴扫树")
    # S008 冰坨砸狼头
    cue(mixkit("dropping-ice-into-a-glass"), T["S008"] + 0.2, -13, note="冰块碎裂")
    cue(mixkit("glass-break-with-hammer-thud"), T["S008"] + 0.2, -12, note="砸中闷响")
    cue(mixkit("cartoon-kitty-begging-meow"), T["S008"] + 0.9, -15, note="胖橘回头愣住")
    # S009 见溪流（静态镜）
    cue(mixkit("cartoon-kitty-begging-meow"), T["S009"] + 0.8, -17, note="发现河流")
    cue(mixkit("forest-birds-singing"), T["S009"] + 1.6, -18, note="翠翠鸣叫")
    # S010 冲刺铺垫（静态镜）
    cue(mixkit("running-through-the-forest"), T["S010"], -8, note="冲刺")
    cue(mixkit("footsteps-in-the-forest-ground"), T["S010"] + 1.4, -12, note="脚步")
    cue(mixkit("aggressive-beast-roar"), T["S010"] + 2.0, -15, note="狼紧追不舍")
    # S011 急刹
    cue(mixkit("cinematic-whoosh-fast-transition"), T["S011"], -2, note="急刹摩擦")
    cue(mixkit("heavy-grass-step"), T["S011"] + 1.0, -3, note="四爪抠地")
    # S012 狼落水
    cue(mixkit("jump-into-the-water"), T["S012"] + 0.2, -11, note="扑通入水")
    cue(mixkit("water-splash"), T["S012"] + 0.3, -10, note="大水花")
    cue(mixkit("cartoon-kitty-begging-meow"), T["S012"] + 0.6, -15, note="翠翠惊呼")
    # S013 狼上岸怒吼
    cue(mixkit("water-splash"), T["S013"], -14, note="甩水")
    cue(mixkit("aggressive-beast-roar"), T["S013"] + 1.2, -12, note="怒吼")
    cue(mixkit("wolf-howling"), T["S013"] + 2.2, -13, note="狼嚎")
    # S014 谋划（静态镜）
    cue(mixkit("forest-birds-singing"), T["S014"] + 0.6, -18, note="翠翠叫")
    cue(mixkit("sweet-kitty-meow"), T["S014"] + 1.6, -18, note="胖橘应声")
    # S015 追逐转场
    cue(mixkit("running-through-the-forest"), T["S015"], -13, note="奔跑")
    cue(mixkit("monster-footstep"), T["S015"] + 1.4, -13, note="狼的沉重脚步")
    # S016 翠翠挑衅
    cue(mixkit("flickering-insect-whoosh"), T["S016"], -14, note="翠翠低飞")
    cue(mixkit("forest-birds-singing"), T["S016"] + 0.9, -16, note="翠翠挑衅叫")
    # S017 撞蜂窝
    cue(mixkit("glass-break-with-hammer-thud"), T["S017"], -2, note="撞上蜂窝闷响")
    cue(mixkit("bee-buzz"), T["S017"] + 0.3, -5, note="蜂群炸窝")
    cue(mixkit("big-bee-hard-flying-sound"), T["S017"] + 0.9, -9, note="蜂群扑出")
    # S018 黄蜂追狼
    cue(mixkit("bee-buzz"), T["S018"], -4, note="蜂群追咬")
    cue(mixkit("cartoon-angry-insect-buzz"), T["S018"] + 0.8, -9, note="蜂群愤怒")
    cue(mixkit("big-bee-hard-flying-sound"), T["S018"] + 1.8, -10, note="蜂群跟随")
    cue(mixkit("aggressive-beast-roar"), T["S018"] + 2.8, -11, note="狼惨叫")
    # S019 树洞喘息（静态镜）
    cue(mixkit("sweet-kitty-meow"), T["S019"] + 0.6, -11, note="胖橘喘气")
    cue(mixkit("cartoon-kitty-begging-meow"), T["S019"] + 1.3, -13, note="胖橘松口气")
    cue(mixkit("forest-birds-singing"), T["S019"] + 1.6, -15, note="翠翠轻叫")
    cue(mixkit("wind-in-the-forest"), T["S019"], -18, note="树洞外风声")
    # S020 结尾灯光
    cue(mixkit("little-birds-singing-in-the-trees"), T["S020"] + 1.0, -7, note="暮色鸟鸣")
    cue(mixkit("wind-in-the-forest"), T["S020"], -11, note="晚风")
    cue(mixkit("footsteps-on-tall-grass"), T["S020"] + 1.8, -12, note="并肩走向灯光")
    cue(mixkit("cartoon-kitty-begging-meow"), T["S020"] + 2.6, -17, note="翠翠招呼")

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
        "episode_id": "E002-forest-draft",
        "duration_s": DUR,
        "mix_path": "episodes/E002-forest/audio/mix-preview.mp3",
        "sfx_source": "Mixkit 免费音效库（真实录音，Mixkit Sound Effects Free License）+ E001 复用音效",
        "bgm_source": "episodes/E001-kite/audio/bgm-xiaokuan.mp3（复用，-19dB，随音效闪避）",
        "cue_count": len(cue_log),
        "cues": cue_log,
    }
    with open(os.path.join(ROOT, "audio.json"), "w", encoding="utf-8") as f:
        json.dump(audio_json, f, ensure_ascii=False, indent=2)
    print(f"[ok] 混音完成：{len(cue_log)} 条 cue（{DUR} 秒）")


if __name__ == "__main__":
    main()
