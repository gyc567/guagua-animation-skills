#!/usr/bin/env python3
"""合成 E002《森林大逃亡》的 70 秒音轨。

音效来源：
  - 复用 E001 的音效库（猫叫、鹦鹉叫、翅膀、爪垫、撞击、风声等）
  - 本集新合成 3 个：wolf-growl（狼吼）、water-splash（落水）、bee-buzz（黄蜂），
    由 FFmpeg 振荡器/噪声滤波合成，属于示意音效，不是实录素材
BGM：复用 E001 的轻快 BGM，压低垫底
输出：audio/mix-preview.mp3（44.1kHz 立体声，70.000 秒）
"""
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E1 = os.path.join(os.path.dirname(ROOT), "E001-kite")
AUDIO = os.path.join(ROOT, "audio")
SFX = os.path.join(AUDIO, "sfx")
os.makedirs(SFX, exist_ok=True)

W, H, FPS = 1080, 1920, 30


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"ffmpeg 失败: {p.stderr[-800:]}")


def synth(name, cmd):
    """用 ffmpeg 合成示意音效。"""
    path = os.path.join(SFX, f"{name}.mp3")
    if not os.path.exists(path):
        run(cmd + [path])
    return path


# ---- 本集新合成的 3 个示意音效 ----
def synth_wolf_growl():
    return synth("wolf-growl", [
        "ffmpeg", "-v", "error", "-f", "lavfi",
        "-i", "sine=frequency=95:duration=1.6:sample_rate=44100",
        "-af", "vibrato=f=7:d=0.7,tremolo=f=22:d=0.45,volume=0.9,afade=t=in:d=0.08:st=0,afade=t=out:st=1.2:d=0.4",
        "-ac", "2", "-b:a", "192k"])


def synth_water_splash():
    return synth("water-splash", [
        "ffmpeg", "-v", "error", "-f", "lavfi",
        "-i", "anoisesrc=d=1.4:c=white:a=0.9:sample_rate=44100",
        "-af", "highpass=f=380,lowpass=f=5200,afade=t=in:d=0.02:st=0,afade=t=out:st=0.5:d=0.9,volume=0.8",
        "-ac", "2", "-b:a", "192k"])


def synth_bee_buzz():
    return synth("bee-buzz", [
        "ffmpeg", "-v", "error", "-f", "lavfi",
        "-i", "sine=frequency=210:duration=2.6:sample_rate=44100",
        "-f", "lavfi", "-i", "sine=frequency=313:duration=2.6:sample_rate=44100",
        "-filter_complex", "[0][1]amix=inputs=2:duration=first,tremolo=f=26:d=0.7,volume=0.7",
        "-ac", "2", "-b:a", "192k"])


def synth_brake_screech():
    return synth("brake-screech", [
        "ffmpeg", "-v", "error", "-f", "lavfi",
        "-i", "anoisesrc=d=0.9:c=pink:a=0.8:sample_rate=44100",
        "-af", "bandpass=f=2200:width=900,afade=t=in:d=0.05:st=0,afade=t=out:st=0.25:d=0.6",
        "-ac", "2", "-b:a", "192k"])


def synth_ice_hit():
    return synth("ice-hit", [
        "ffmpeg", "-v", "error", "-f", "lavfi",
        "-i", "anoisesrc=d=0.6:c=white:a=0.8:sample_rate=44100",
        "-af", "highpass=f=1800,lowpass=f=9000,afade=t=in:d=0.01:st=0,afade=t=out:st=0.08:d=0.5",
        "-ac", "2", "-b:a", "192k"])


# ---- 复用 E001 音效 ----
def e1_sfx(name):
    src = os.path.join(E1, "audio", "sfx", f"{name}.mp3")
    dst = os.path.join(SFX, f"{name}.mp3")
    if os.path.exists(src) and not os.path.exists(dst):
        subprocess.run(["cp", src, dst], check=True)
    return dst


def main():
    for n in ("paw-grass", "wing-flutter", "meow-cat", "squawk-parrot", "gasp",
              "surprise-tink", "thud-root", "rising-wind", "ambience-field",
              "flock-wings", "click"):
        e1_sfx(n)
    synth_wolf_growl()
    synth_water_splash()
    synth_bee_buzz()
    synth_brake_screech()
    synth_ice_hit()

    shots = json.load(open(os.path.join(ROOT, "shots.json"), encoding="utf-8"))["shots"]
    start = {s["shot_id"]: s["start_s"] for s in shots}
    dur = {s["shot_id"]: s["duration_s"] for s in shots}

    # (cue 名, 起始秒, 音量dB)
    cues = [
        ("thud-root", start["S001"], -12),
        ("paw-grass", start["S001"] + 0.3, -16),
        ("gasp", start["S001"] + 1.2, -14),
        ("squawk-parrot", start["S002"] + 1.0, -16),
        ("wing-flutter", start["S003"], -13),
        ("thud-root", start["S003"] + 0.8, -15),
        ("wolf-growl", start["S004"], -11),
        ("wolf-growl", start["S005"], -14),
        ("paw-grass", start["S006"], -15),
        ("paw-grass", start["S006"] + 1.6, -15),
        ("paw-grass", start["S007"], -15),
        ("ice-hit", start["S008"], -9),
        ("thud-root", start["S008"], -13),
        ("surprise-tink", start["S008"] + 0.4, -16),
        ("squawk-parrot", start["S009"] + 0.6, -15),
        ("paw-grass", start["S010"], -16),
        ("brake-screech", start["S011"], -11),
        ("water-splash", start["S012"], -8),
        ("gasp", start["S012"] + 0.2, -14),
        ("water-splash", start["S013"], -13),
        ("wolf-growl", start["S013"] + 1.0, -12),
        ("squawk-parrot", start["S014"], -15),
        ("paw-grass", start["S015"], -15),
        ("wing-flutter", start["S016"], -13),
        ("squawk-parrot", start["S016"] + 0.8, -14),
        ("thud-root", start["S017"], -10),
        ("bee-buzz", start["S017"] + 0.3, -10),
        ("bee-buzz", start["S018"], -9),
        ("flock-wings", start["S018"], -13),
        ("meow-cat", start["S019"], -17),
        ("rising-wind", start["S020"], -15),
    ]
    bgm = os.path.join(E1, "audio", "bgm-xiaokuan.mp3")
    total = 70.0

    inputs = [bgm]
    for name, _, _ in cues:
        inputs.append(os.path.join(SFX, f"{name}.mp3"))

    filters = []
    labels = []
    for i, (name, at, db) in enumerate(cues):
        src = i + 1
        filters.append(f"[{src}:a]adelay={int(at*1000)}|{int(at*1000)},volume={db}dB[a{i}]")
        labels.append(f"[a{i}]")
    mix = "".join(labels) + f"amix=inputs={len(cues)}:normalize=0:dropout_transition=0[mix]"
    filters.append(mix)
    # BGM 压低垫底
    filters.append(f"[0:a]volume=-21dB[bgm0];[bgm0]atrim=0:{total},asetpts=N/SR/TB[bgm]")
    filters.append(f"[bgm][mix]amix=inputs=2:normalize=0:dropout_transition=0,volume=4dB[out]")

    cmd = ["ffmpeg", "-v", "error", "-y"]
    for p in inputs:
        cmd += ["-i", p]
    cmd += ["-filter_complex", ";".join(filters), "-map", "[out]",
            "-t", str(total), "-ac", "2", "-ar", "44100",
            os.path.join(AUDIO, "mix-preview.mp3")]
    run(cmd)

    audio_json = {
        "episode_id": "E002-forest-draft",
        "duration_s": total,
        "mix_path": "episodes/E002-forest/audio/mix-preview.mp3",
        "source_bgm": "episodes/E001-kite/audio/bgm-xiaokuan.mp3（复用）",
        "synthesized_sfx": ["wolf-growl", "water-splash", "bee-buzz", "brake-screech", "ice-hit"],
        "reused_sfx": ["paw-grass", "wing-flutter", "meow-cat", "squawk-parrot", "gasp",
                       "surprise-tink", "thud-root", "rising-wind", "ambience-field",
                       "flock-wings", "click"],
        "cues": [{"name": n, "at_s": at, "gain_db": db} for n, at, db in cues],
    }
    with open(os.path.join(ROOT, "audio.json"), "w", encoding="utf-8") as f:
        json.dump(audio_json, f, ensure_ascii=False, indent=2)
    print(f"[ok] 混音完成: {len(cues)} 条 cue，{total} 秒")


if __name__ == "__main__":
    main()
