#!/usr/bin/env python3
"""动画生产流水线（总调度）。

一条命令跑完一集的媒体生产，阶段可单独执行、可断点续跑、付费前必须确认。

阶段：
  plan   校验输入、算预算（不花钱）
  keys   生成关键帧（花钱，需 --confirm）→ 列出待人工审的关键镜
  anim   生成镜头动画（花钱，需 --confirm）
  sound  混音（0 成本）
  cut    剪辑合成（0 成本）
  verify 三张量化验收表 + 成片硬性检查
  pack   更新 episode.json 与生产日志

用法：
  python3 tools/pipeline.py E002-forest --stage plan
  python3 tools/pipeline.py E002-forest --stage all --dry-run
  python3 tools/pipeline.py E003-lantern --stage keys --confirm
  python3 tools/pipeline.py E002-forest --stage verify
"""
import argparse
import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

from lib import budget, qc, render, xyq  # noqa: E402

STAGES = ["plan", "keys", "anim", "sound", "cut", "verify", "pack"]
PAID = {"keys", "anim"}


def ep_root(ep):
    return os.path.join(REPO, "episodes", ep)


def load_json(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_json(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def episode_meta(root):
    return load_json(os.path.join(root, "episode.json"), {}) or {}


def shots_of(root):
    d = load_json(os.path.join(root, "shots.json"), {"shots": []})
    return d.get("shots", [])


def append_log(root, line):
    day = time.strftime("%Y-%m-%d")
    p = os.path.join(REPO, "docs", "production-log", f"{day}.md")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")


# ---------------- 各阶段实现 ----------------

def stage_plan(root, args, meta):
    shots = shots_of(root)
    need = ["story.md", "characters.json", "shots.json"]
    missing = [n for n in need if not os.path.exists(os.path.join(root, n))]
    static = [s["shot_id"] for s in shots if s.get("static_ok")]
    bal = xyq.balance()
    money = meta.get("money_shots", [])
    plan = budget.plan(shots, tier=meta.get("tier", "mini"), money_shots=money,
                       static_shots=static)
    print(f"[plan] 集: {os.path.basename(root)}｜镜头 {len(shots)}｜静态兜底 {len(static)}")
    print("[plan] " + budget.render_plan(plan, bal).replace("\n", "\n[plan] "))
    prices = budget.probe_prices()
    if prices:
        print(f"[plan] 模型探测: 可用档位 {prices['available']}（{prices['fetched_at']}）")
    else:
        print("[plan] ⚠️ 模型探测失败，付费阶段将拒绝提交")
    if missing:
        print(f"[plan] ❌ 缺少输入: {missing}")
        return False
    return True


def _manifest(root, name):
    return load_json(os.path.join(root, f"{name}-manifest.json"), {}) or {}


def _save_manifest(root, name, data):
    save_json(os.path.join(root, f"{name}-manifest.json"), data)


def stage_keys(root, args, meta):
    """生成关键帧。参考图与提示词全部来自数据（prompts.json / characters.json）。"""
    shots = shots_of(root)
    only = set(args.shots or [])
    if only:
        shots = [s for s in shots if s["shot_id"] in only]
    # 只算待生成的镜头：已完成的不该再计入预算
    pending = [s for s in shots
               if not os.path.exists(os.path.join(root, "keyframes", f"{s['shot_id']}.png"))]
    static = [s["shot_id"] for s in shots if s.get("static_ok")]
    bal = xyq.balance()
    money = meta.get("money_shots", [])
    plan = budget.plan(pending, tier=meta.get("tier", "mini"), money_shots=money,
                       static_shots=static, include_images=True)
    print(f"[keys] 待生成 {len(pending)} 张（已完成 {len(shots)-len(pending)} 张）")
    keys_only = dict(plan, video_cost=0.0, total_cost=plan["image_cost"])
    print("[keys] " + budget.render_plan(keys_only, bal).replace("\n", "\n[keys] "))
    if args.dry_run:
        print("[keys] dry-run：未提交任何任务")
        return True
    if not args.confirm:
        print("[keys] ❌ 付费阶段需要 --confirm（按你的要求，每次付费生成前都要确认）")
        return False
    if bal is not None and plan["image_cost"] > bal:
        print(f"[keys] ❌ 余额 {bal:.0f} 分不足以覆盖关键帧 {plan['image_cost']:.0f} 分")
        return False

    style, char_text, shot_prompts = render.load_plan(root)
    refs_map = (load_json(os.path.join(root, "prompts.json"), {}) or {}).get("refs", {})
    ref_base = os.path.join(root, "reference-images")
    manifest = _manifest(root, "keyframes")
    os.makedirs(os.path.join(root, "keyframes"), exist_ok=True)
    dl = os.path.join(root, "xyq_output", "keyframes")
    items = []
    for sid in sorted(shot_prompts.keys()):
        if only and sid not in only:
            continue
        dest = os.path.join(root, "keyframes", f"{sid}.png")
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            print(f"[keys] skip {sid}（已存在）")
            continue
        sp = shot_prompts[sid]
        prompt = render.render(root, sid, sp.get("refs"), sp.get("body"), style, char_text)
        refs = [os.path.join(ref_base, refs_map[r]) for r in sp.get("refs", [])
                if r in refs_map and os.path.exists(os.path.join(ref_base, refs_map[r]))]
        t = xyq.generate_image(prompt, model=meta.get("image_model", "智能图片V2.5 Pro"),
                               refs=refs, ratio="3", resolution="1K", effort="medium")
        manifest.setdefault(sid, {}).update({"thread_id": t["thread_id"], "run_id": t["run_id"],
                                              "refs": sp.get("refs"), "submitted_at":
                                              time.strftime("%Y-%m-%dT%H:%M:%S")})
        res = xyq.wait(t["thread_id"], t["run_id"], dl)
        out = xyq.find_output(res)
        if out:
            import shutil
            shutil.copy(out, dest)
            chk = qc.check_keyframe(dest)
            manifest[sid].update({"image_path": f"keyframes/{sid}.png",
                                  "status": "generated" if chk["ok"] else "needs_regen",
                                  "check": chk})
            items.append({"shot": sid, "cost": budget.IMAGE_COST_EACH})
            print(f"[keys] ok {sid}" + ("" if chk["ok"] else f" ⚠️ {chk['reason']}"))
        else:
            manifest[sid].update({"status": res.get("status", "unknown")})
            print(f"[keys] FAIL {sid} status={res.get('status')}")
        _save_manifest(root, "keyframes", manifest)
        if items:                      # 逐条入账，进程被杀也不丢成本记录
            budget.record(root, "keyframes", items)
            items = []
    print("[keys] 完成。请人工审关键镜：" + ", ".join(meta.get("key_shots", [])))
    return True


def stage_anim(root, args, meta):
    shots = shots_of(root)
    only = set(args.shots or [])
    if only:
        shots = [s for s in shots if s["shot_id"] in only]
    static = {s["shot_id"] for s in shots if s.get("static_ok")}
    pending = [s for s in shots
               if not os.path.exists(os.path.join(root, "clips", f"{s['shot_id']}.mp4"))]
    bal = xyq.balance()
    plan = budget.plan(pending, tier=meta.get("tier", "mini"),
                       money_shots=meta.get("money_shots", []), static_shots=static,
                       include_images=False)
    print(f"[anim] 待生成 {len(pending)} 镜（已完成 {len(shots)-len(pending)} 镜）")
    print("[anim] " + budget.render_plan(plan, bal).replace("\n", "\n[anim] "))
    if args.dry_run:
        print("[anim] dry-run：未提交任何任务")
        return True
    if not args.confirm:
        print("[anim] ❌ 付费阶段需要 --confirm")
        return False
    if bal is not None and plan["video_cost"] > bal:
        print(f"[anim] ❌ 余额 {bal:.0f} 分不足以覆盖视频 {plan['video_cost']:.0f} 分")
        return False

    manifest = _manifest(root, "clips")
    dl = os.path.join(root, "xyq_output", "clips")
    os.makedirs(os.path.join(root, "clips"), exist_ok=True)
    items = []
    for s in shots:
        sid = s["shot_id"]
        if sid in static:
            continue
        if only and sid not in only:
            continue
        dest = os.path.join(root, "clips", f"{sid}.mp4")
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            continue
        kf = os.path.join(root, "keyframes", f"{sid}.png")
        if not os.path.exists(kf):
            print(f"[anim] MISS {sid}：缺关键帧")
            continue
        vp = load_json(os.path.join(root, "video_prompts.json"), {}) or {}
        prompt = vp.get("shots", {}).get(sid) or s.get("action", "")
        if vp.get("constraint"):
            prompt = f"{prompt} {vp['constraint']}"
        dur = max(4, int(round(float(s["duration_s"]))))
        model_key = xyq.resolve_video_key(meta.get("video_model_name", "Seedance 2.0 Mini 体验版"))
        t = xyq.generate_video(prompt, model=model_key,
                               image=[kf], duration=dur, ratio="9:16")
        manifest.setdefault(sid, {}).update({"thread_id": t["thread_id"], "run_id": t["run_id"],
                                              "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
        res = xyq.wait(t["thread_id"], t["run_id"], dl)
        out = xyq.find_output(res)
        if out:
            import shutil
            shutil.copy(out, dest)
            manifest[sid].update({"video_path": f"clips/{sid}.mp4", "status": "generated"})
            items.append({"shot": sid, "cost": round(plan["video_cost"] / max(1, len(plan["video_shots"])), 1)})
            print(f"[anim] ok {sid}")
        else:
            manifest[sid].update({"status": res.get("status", "unknown")})
            print(f"[anim] FAIL {sid} status={res.get('status')}")
        _save_manifest(root, "clips", manifest)
        if items:
            budget.record(root, "clips", items)
            items = []
    return True


def stage_sound(root, args, meta):
    script = os.path.join(root, "scripts", "build_mix.py")
    if not os.path.exists(script):
        print("[sound] 缺少 scripts/build_mix.py")
        return False
    r = subprocess.run([sys.executable, script], capture_output=True, text=True)
    print(r.stdout[-3000:])
    if r.returncode != 0:
        print(r.stderr[-1500:])
        return False
    return True


def stage_cut(root, args, meta):
    script = os.path.join(root, "scripts", "build_final.py")
    if not os.path.exists(script):
        print("[cut] 缺少 scripts/build_final.py")
        return False
    r = subprocess.run([sys.executable, script], capture_output=True, text=True)
    print(r.stdout[-2000:])
    if r.returncode != 0:
        print(r.stderr[-1500:])
        return False
    return True


def stage_verify(root, args, meta):
    shots = shots_of(root)
    final = os.path.join(root, meta.get("output", "final.mp4"))
    mix = os.path.join(root, "audio", "mix-preview.mp3")
    results = {}
    ok = True
    if os.path.exists(mix):
        cov = qc.shot_coverage(mix, shots)
        results["audio_coverage"] = {"pass": cov["pass"], "weak": cov["weak"],
                                     "rows": cov["rows"]}
        ok = ok and cov["pass"]
        print(f"[verify] 逐镜 RMS 覆盖：{'全部达标' if cov['pass'] else '偏弱 ' + ','.join(cov['weak'])}")
    if os.path.exists(final):
        jc = qc.cut_jumps(final, shots)
        results["cut_jumps"] = {"pass": jc["pass"], "max": jc["max"],
                                "frames_over_threshold": jc["frames_over_threshold"]}
        ok = ok and jc["pass"]
        print(f"[verify] 切点跳变：最大帧差 {jc['max']:.1f}，>30 的帧 {jc['frames_over_threshold']}")
        fin = qc.check_final(final, expect_duration=float(meta.get("target_duration_s", 70.0)))
        results["final_check"] = fin
        ok = ok and fin["pass"]
        print(f"[verify] 成片检查：{'通过' if fin['pass'] else fin['issues']}")
    save_json(os.path.join(root, "verify-report.json"), results)
    print(f"[verify] 总判定：{'✅ 通过' if ok else '❌ 未通过'}")
    return ok


def stage_pack(root, args, meta):
    meta_path = os.path.join(root, "episode.json")
    meta = episode_meta(root)
    led = load_json(os.path.join(root, "cost-ledger.json"), {"grand_total": 0})
    meta["credit_spent"] = led.get("grand_total", 0)
    verify = load_json(os.path.join(root, "verify-report.json"), {})
    meta["verify"] = {k: v.get("pass") for k, v in verify.items()}
    meta["output"] = meta.get("output", "final.mp4")
    save_json(meta_path, meta)
    append_log(root, f"- 流水线执行（{time.strftime('%H:%M:%S')}）：阶段 {', '.join(args.stages)}；"
                     f"累计消耗 {meta['credit_spent']} 积分；验收 {meta['verify']}")
    print(f"[pack] episode.json 已更新，累计消耗 {meta['credit_spent']} 积分")
    return True


RUNNERS = {"plan": stage_plan, "keys": stage_keys, "anim": stage_anim, "sound": stage_sound,
           "cut": stage_cut, "verify": stage_verify, "pack": stage_pack}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--stage", default="all", help="阶段名或 all：" + "/".join(STAGES))
    ap.add_argument("--confirm", action="store_true", help="确认付费生成（keys/anim 阶段必须）")
    ap.add_argument("--dry-run", action="store_true", help="只打印计划，不提交任何任务")
    ap.add_argument("--shots", default="", help="只处理指定镜号，逗号分隔（分批验证用）")
    a = ap.parse_args()

    root = ep_root(a.episode)
    if not os.path.isdir(root):
        sys.exit(f"集不存在: {root}")
    a.shots = [x.strip().upper() for x in a.shots.split(",") if x.strip()]
    stages = STAGES if a.stage == "all" else [a.stage]
    for s in stages:
        if s not in RUNNERS:
            sys.exit(f"未知阶段: {s}")
    a.stages = stages

    meta = episode_meta(root)
    for s in stages:
        print(f"\n=== [{s}] {os.path.basename(root)} ===")
        ok = RUNNERS[s](root, a, meta)
        if not ok and s in ("keys", "anim"):
            print(f"[pipeline] {s} 未执行后续步骤（需要确认或预算不足）")
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
