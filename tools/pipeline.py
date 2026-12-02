#!/usr/bin/env python3
"""动画生产流水线（总调度）。

provider 路由规则（重要）：
- 默认 `--provider cloud`：关键帧与镜头动画走小云雀（按积分），**完全不碰本地运行时**
- `--provider local`：关键帧与镜头动画走本地 ComfyUI（0 积分），需本机 ComfyUI 在运行；
  若 ComfyUI 不可用则**明确报错并退出，不静默回退云端**
- `review` 阶段使用本地视觉模型（ollama），属于本地能力，**不在默认阶段链里**，
  必须显式 `--stage review --provider local` 才会执行

分层：
- tools/lib/   共享核心（云端与本地都用；不 import 任何本地模块）
- tools/local/ 本地专用（ComfyUI 客户端、ollama 视觉预筛），只在需要时懒加载
"""
import argparse
import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

from lib import board, budget, qc, render, xyq  # noqa: E402
from evolve import ledger, lint as evolve_lint, rules as evolve_rules  # noqa: E402

# 默认阶段链：纯云端链路，不含任何本地能力
STAGES = ["plan", "lint", "keys", "anim", "sound", "cut", "verify", "pack"]
# 需要显式本地授权的阶段
LOCAL_STAGES = {"review"}


def local_module(name):
    """懒加载本地模块：只有真正要用本地能力时才 import，避免本地依赖缺失拖垮云端路径。"""
    try:
        mod = __import__(f"local.{name}", fromlist=[name])
        return mod
    except Exception as e:
        raise SystemExit(f"[local] 本地模块 {name} 不可用: {e}\n"
                         f"        请确认本机已安装并启动对应运行时（ComfyUI / ollama）")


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
    return (load_json(os.path.join(root, "shots.json"), {"shots": []}) or {}).get("shots", [])


def append_log(root, line):
    day = time.strftime("%Y-%m-%d")
    p = os.path.join(REPO, "docs", "production-log", f"{day}.md")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")


def provider_is_local(args):
    return args.provider == "local"


# ---------------- 各阶段实现 ----------------

def stage_plan(root, args, meta):
    shots = shots_of(root)
    missing = [n for n in ("story.md", "characters.json", "shots.json")
               if not os.path.exists(os.path.join(root, n))]
    static = [s["shot_id"] for s in shots if s.get("static_ok")]
    print(f"[plan] 集: {os.path.basename(root)}｜镜头 {len(shots)}｜静态兜底 {len(static)}")
    print(f"[plan] provider: {args.provider}"
          + ("（本地 ComfyUI，0 积分）" if provider_is_local(args) else "（小云雀，按积分）"))

    if provider_is_local(args):
        comfy = local_module("comfy_client")
        h = comfy.health()
        print(f"[plan] 本地 ComfyUI: {'✅ ' + h.get('version', '') if h.get('ok') else '❌ 不可用：' + str(h.get('error'))}")
        if not h.get("ok"):
            print("[plan] ❌ provider=local 但 ComfyUI 不可用；不会自动回退到云端")
            return False
        plan = budget.plan(shots, tier=meta.get("tier", "mini"), money_shots=meta.get("money_shots", []),
                           static_shots=static, include_images=True)
        plan["video_cost"] = 0.0
        plan["total_cost"] = 0.0
        print("[plan] 本地生图/生视频：不消耗积分（关键帧与视频均为 0）")
    else:
        bal = xyq.balance()
        money = meta.get("money_shots", [])
        plan = budget.plan(shots, tier=meta.get("tier", "mini"), money_shots=money,
                           static_shots=static)
        print("[plan] " + budget.render_plan(plan, bal).replace("\n", "\n[plan] "))
        prices = budget.probe_prices()
        print(f"[plan] 模型探测: {'可用档位 ' + str(prices['available']) if prices else '❌ 失败，付费阶段将拒绝提交'}")
    if missing:
        print(f"[plan] ❌ 缺少输入: {missing}")
        return False
    return True


def _manifest(root, name):
    return load_json(os.path.join(root, f"{name}-manifest.json"), {}) or {}


def _save_manifest(root, name, data):
    save_json(os.path.join(root, f"{name}-manifest.json"), data)


def pick_local_init(root, shots, sid, refs, mode="scene"):
    """挑本地 img2img 的起始图。

    实测：用"角色设定表"当起点会继承白底、丢掉场景；用**同场景的已有关键帧**当起点，
    角色与场景都能保住。所以默认 scene 模式：往前找最近一张已存在的关键帧。
    """
    if mode == "ref":
        return refs[0] if refs else None
    order = [s["shot_id"] for s in shots]
    if sid in order:
        i = order.index(sid)
        for prev in reversed(order[:i]):
            cand = os.path.join(root, "keyframes", f"{prev}.png")
            if os.path.exists(cand) and os.path.getsize(cand) > 0:
                return cand
    return refs[0] if refs else None


def stage_keys(root, args, meta):
    """生成关键帧。cloud → 小云雀；local → 本地 ComfyUI。"""
    shots = shots_of(root)
    only = set(args.shots or [])
    if only:
        shots = [s for s in shots if s["shot_id"] in only]
    pending = [s for s in shots
               if not os.path.exists(os.path.join(root, "keyframes", f"{s['shot_id']}.png"))]
    static = [s["shot_id"] for s in shots if s.get("static_ok")]
    print(f"[keys] 待生成 {len(pending)} 张（已完成 {len(shots)-len(pending)} 张）")

    # 付费前机检：有 FAIL 就别提交，白烧积分
    gate = stage_lint(root, args, meta)
    if not gate:
        print("[gate] 机检有 FAIL，已阻止提交（避免烧积分）")
        return False

    if provider_is_local(args):
        comfy = local_module("comfy_client")
        if not comfy.health().get("ok"):
            print("[keys] ❌ provider=local 但 ComfyUI 不可用；不会自动回退到云端")
            return False
        print("[keys] 本地后端：0 积分（MPS 上 1024 会溢出，默认 512 生成后放大）")
    else:
        bal = xyq.balance()
        plan = budget.plan(pending, tier=meta.get("tier", "mini"), money_shots=meta.get("money_shots", []),
                           static_shots=static, include_images=True)
        keys_only = dict(plan, video_cost=0.0, total_cost=plan["image_cost"])
        print("[keys] " + budget.render_plan(keys_only, bal).replace("\n", "\n[keys] "))
        if args.dry_run:
            print("[keys] dry-run：未提交任何任务")
            return True
        if not args.confirm:
            print("[keys] ❌ 付费阶段需要 --confirm")
            return False
        if bal is not None and plan["image_cost"] > bal:
            print(f"[keys] ❌ 余额 {bal:.0f} 分不足以覆盖关键帧 {plan['image_cost']:.0f} 分")
            return False

    if args.dry_run:
        print("[keys] dry-run：未提交任何任务")
        return True

    style, char_text, shot_prompts = render.load_plan(root)
    refs_map = (load_json(os.path.join(root, "prompts.json"), {}) or {}).get("refs", {})
    ref_base = os.path.join(root, "reference-images")
    manifest = _manifest(root, "keyframes")
    os.makedirs(os.path.join(root, "keyframes"), exist_ok=True)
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

        if provider_is_local(args):
            comfy = local_module("comfy_client")
            size = args.local_size
            # 尺寸必须对齐到 16 的倍数（MPS 对非整除尺寸会直接报错）
            w = (size // 16) * 16
            h = (w * 16 // 9 // 16) * 16 if args.local_ratio == "9:16" else w
            init = pick_local_init(root, shots, sid, refs, args.local_init)
            if init:
                comfy.generate_img2img(prompt, init, dest, denoise=args.local_denoise,
                                       width=w, height=h, seed=int(time.time()) % 100000)
            else:
                comfy.generate_image(prompt, dest, width=w, height=h, seed=int(time.time()) % 100000)
            manifest.setdefault(sid, {}).update({"backend": "comfyui-local", "status": "generated",
                                                  "image_path": f"keyframes/{sid}.png"})
            _save_manifest(root, "keyframes", manifest)
            items.append({"shot": sid, "cost": 0})
            print(f"[keys] ok {sid}（本地 ComfyUI，0 积分）")
            continue

        t = xyq.generate_image(prompt, model=meta.get("image_model", "智能图片V2.5 Pro"),
                               refs=refs, ratio="3", resolution="1K", effort="medium")
        manifest.setdefault(sid, {}).update({"backend": "xyq", "thread_id": t["thread_id"],
                                              "run_id": t["run_id"], "refs": sp.get("refs"),
                                              "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
        res = xyq.wait(t["thread_id"], t["run_id"], os.path.join(root, "xyq_output", "keyframes"))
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
        if items:
            budget.record(root, "keyframes", items)
            items = []
    if items:
        budget.record(root, "keyframes", items)
    print("[keys] 完成。请人工审关键镜：" + ", ".join(meta.get("key_shots", [])))
    return True


def stage_anim(root, args, meta):
    """生成镜头动画。cloud → 小云雀；local → 本地 ComfyUI（Wan 2.2 5B 图生视频）。"""
    shots = shots_of(root)
    only = set(args.shots or [])
    if only:
        shots = [s for s in shots if s["shot_id"] in only]
    static = {s["shot_id"] for s in shots if s.get("static_ok")}
    pending = [s for s in shots
               if not os.path.exists(os.path.join(root, "clips", f"{s['shot_id']}.mp4"))]
    print(f"[anim] 待生成 {len(pending)} 镜（已完成 {len(shots)-len(pending)} 镜）")

    # 付费前机检：有 FAIL 就别提交，白烧积分
    gate = stage_lint(root, args, meta)
    if not gate:
        print("[gate] 机检有 FAIL，已阻止提交（避免烧积分）")
        return False

    if provider_is_local(args):
        comfy = local_module("comfy_client")
        if not comfy.health().get("ok"):
            print("[anim] ❌ provider=local 但 ComfyUI 不可用；不会自动回退到云端")
            return False
        print("[anim] 本地后端：0 积分（LTX-2.3 / 10Eros GGUF 图生视频，本地较慢但免费）")
    else:
        bal = xyq.balance()
        plan = budget.plan(pending, tier=meta.get("tier", "mini"),
                           money_shots=meta.get("money_shots", []), static_shots=static,
                           include_images=False)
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

    if args.dry_run:
        print("[anim] dry-run：未提交任何任务")
        return True

    vp = load_json(os.path.join(root, "video_prompts.json"), {}) or {}
    manifest = _manifest(root, "clips")
    dl = os.path.join(root, "xyq_output", "clips")
    os.makedirs(os.path.join(root, "clips"), exist_ok=True)
    items = []
    for s in shots:
        sid = s["shot_id"]
        if sid in static or (only and sid not in only):
            continue
        dest = os.path.join(root, "clips", f"{sid}.mp4")
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            continue
        kf = os.path.join(root, "keyframes", f"{sid}.png")
        if not os.path.exists(kf):
            print(f"[anim] MISS {sid}：缺关键帧")
            continue
        prompt = assemble_video_prompt(root, sid, s, vp)
        dur = max(4, int(round(float(s["duration_s"]))))

        if provider_is_local(args):
            # 本地视频：LTX-2.3 (10Eros GGUF) 图生视频，实测 MPS 上可用
            from evolve import reflect
            ltx = local_module("ltx_video")
            try:
                ltx.generate(prompt, kf, dest, width=args.local_vw, height=args.local_vh,
                             length=args.local_frames, steps=args.local_steps, cfg=args.local_cfg,
                             fps=args.local_fps, seed=int(time.time()) % 100000,
                             lora_name=args.local_lora or None, lora_strength=args.local_lora_strength)
            except Exception as exc:
                known = reflect.capture_error(root, sid, "anim", exc, prompt=prompt)
                print(f"[anim] FAIL {sid}：{known['seen'][:200]}")
                if known.get("known"):
                    print(f"[anim] 这个坑账本里有 {known['known']}：{known.get('do')}")
                manifest.setdefault(sid, {}).update({"backend": "comfyui-local", "status": "failed",
                                                      "error": known["seen"][:300]})
                _save_manifest(root, "clips", manifest)
                continue
            body = (vp.get("shots") or {}).get(sid) or s.get("action", "")
            observed = reflect.observe_clip(root, sid, dest, body, stage="anim", cost=0)
            status = "generated" if observed["result"] == "passed" else "low_motion"
            manifest.setdefault(sid, {}).update({"backend": "comfyui-local", "status": status,
                                                  "video_path": f"clips/{sid}.mp4",
                                                  "motion": round(observed["motion"], 2)})
            _save_manifest(root, "clips", manifest)
            items.append({"shot": sid, "cost": 0})
            flag = "" if observed["result"] == "passed" else f" ⚠️ 动作均值 {observed['motion']:.2f}，已记失败，这段提示词下次会被挡住"
            print(f"[anim] ok {sid}（本地 ComfyUI，0 积分）{flag}")
            continue

        model_key = xyq.resolve_video_key(meta.get("video_model_name", "Seedance 2.0 Mini 体验版"))
        t = xyq.generate_video(prompt, model=model_key, image=[kf], duration=dur, ratio="9:16")
        manifest.setdefault(sid, {}).update({"backend": "xyq", "thread_id": t["thread_id"],
                                              "run_id": t["run_id"], "model": model_key,
                                              "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
        res = xyq.wait(t["thread_id"], t["run_id"], dl)
        out = xyq.find_output(res)
        if out:
            import shutil
            shutil.copy(out, dest)
            manifest[sid].update({"video_path": f"clips/{sid}.mp4", "status": "generated"})
            items.append({"shot": sid, "cost": round(budget.PRICE_PER_SEC[meta.get("tier", "mini")] * dur, 1)})
            print(f"[anim] ok {sid}")
        else:
            manifest[sid].update({"status": res.get("status", "unknown")})
            print(f"[anim] FAIL {sid} status={res.get('status')}")
        _save_manifest(root, "clips", manifest)
        if items:
            budget.record(root, "clips", items)
            items = []
    if items:
        budget.record(root, "clips", items)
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


def assemble_video_prompt(root, sid, shot, vp=None):
    """最终送给模型的提示词。数量约束逐镜给，不能写进全局。"""
    vp = vp if vp is not None else (load_json(os.path.join(root, "video_prompts.json"), {}) or {})
    prompt = (vp.get("shots") or {}).get(sid) or (shot or {}).get("action", "")
    if vp.get("constraint"):
        prompt = f"{prompt} {vp['constraint']}"
    subjects = board.cast_from_prompts(root).get(sid, [])
    return f"{prompt} {board.count_clause(subjects)}"


def stage_lint(root, args, meta):
    """机检：把经验变成拦截。有 FAIL 时阻断后续付费阶段。"""
    params = {
        "local_vw": args.local_vw, "local_vh": args.local_vh, "local_size": args.local_size,
        "local_frames": args.local_frames, "local_steps": args.local_steps,
        "local_cfg": args.local_cfg, "local_fps": args.local_fps,
        "local_lora_strength": args.local_lora_strength,
        "text_encoder": meta.get("text_encoder", "gemma-3-12b-it-ablit-norms-biproj-fp8mixed"),
        "vae": meta.get("vae", "LTX23_video_vae_bf16"),
    }
    findings = evolve_lint.check(root, params)
    evolve_lint.report(findings)
    has_fail = any(
        next((r["level"] for r in evolve_rules.RULES if r["id"] == f.get("rule")), "INFO") == "FAIL"
        for f in findings)
    print(f"[lint] 规则 {len(evolve_rules.RULES)} 条｜账本 {ledger.stats()['active']} 条经验")
    return not has_fail


def stage_review(root, args, meta):
    """本地视觉模型预筛（本地能力，需显式授权）。"""
    if not provider_is_local(args):
        print("[review] 该阶段使用本地视觉模型（ollama）。请显式加 --provider local 后再运行。")
        return False
    vlm = local_module("vlm_review")
    shots = shots_of(root)
    cast_map = board.cast_from_prompts(root)
    chk = board.check_cast_consistency(root, shots)
    if not chk["pass"]:
        print(f"[review] ⚠️ shots.cast 与 prompts.subjects 有 {len(chk['issues'])} 处漂移："
              f"{[i['shot_id'] for i in chk['issues']]}")
    rep = vlm.review_episode(root, shots, cast_map=cast_map,
                             only=set(args.shots) if args.shots else None)
    print(f"[review] 可疑镜头 {len(rep['suspect'])} 个：{rep['suspect'] or '无'}")
    print(f"[review] 报告：{os.path.join(root, 'review-report.json')}")
    return True


def stage_verify(root, args, meta):
    shots = shots_of(root)
    results = {}
    ok = True
    chk = board.check_cast_consistency(root, shots)
    results["cast_consistency"] = {"pass": chk["pass"], "issues": chk.get("issues", [])}
    ok = ok and chk["pass"]
    print(f"[verify] 分镜出场表一致性：{'✅' if chk['pass'] else '❌ ' + str(chk.get('issues'))}")

    final = os.path.join(root, meta.get("output", "final.mp4"))
    mix = os.path.join(root, "audio", "mix-preview.mp3")
    if os.path.exists(mix):
        cov = qc.shot_coverage(mix, shots)
        results["audio_coverage"] = {"pass": cov["pass"], "weak": cov["weak"], "rows": cov["rows"]}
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
    meta = episode_meta(root)
    led = load_json(os.path.join(root, "cost-ledger.json"), {"grand_total": 0})
    meta["credit_spent"] = led.get("grand_total", 0)
    verify = load_json(os.path.join(root, "verify-report.json"), {})
    meta["verify"] = {k: v.get("pass") for k, v in verify.items()}
    meta["output"] = meta.get("output", "final.mp4")
    meta["last_provider"] = args.provider
    attempts = evolve_lint.load_attempts(root)
    if attempts:
        total = sum(a.get("count", 0) for a in attempts.values())
        meta["reroll_stats"] = {"shots_attempted": len(attempts), "total_attempts": total,
                                "avg_per_shot": round(total / max(1, len(attempts)), 2),
                                "worst": max((a.get("count", 0) for a in attempts.values()), default=0)}
    save_json(os.path.join(root, "episode.json"), meta)
    append_log(root, f"- 流水线执行（{time.strftime('%H:%M:%S')}）：provider={args.provider}；"
                     f"阶段 {', '.join(args.stages)}；累计消耗 {meta['credit_spent']} 积分；"
                     f"验收 {meta['verify']}")
    print(f"[pack] episode.json 已更新，累计消耗 {meta['credit_spent']} 积分")
    return True


def stage_doctor(root, args, meta):
    """体检：检查各后端可用性（只查状态，不生成内容）。"""
    print("[doctor] 云端（小云雀）")
    st = xyq.balance()
    print(f"  余额: {'%.0f 分' % st if st is not None else '❌ 查询失败（未登录？）'}")
    prices = budget.probe_prices()
    print(f"  模型: {prices['available'] if prices else '❌ 探测失败'}")
    print("[doctor] 本地（仅在明确要求本地时使用）")
    try:
        comfy = local_module("comfy_client")
        h = comfy.health()
        print(f"  ComfyUI: {'✅ ' + str(h.get('version')) + '，空闲内存 ' + str(h.get('ram_free_gb')) + ' GB' if h.get('ok') else '❌ ' + str(h.get('error'))}")
    except SystemExit as e:
        print(f"  ComfyUI: {e}")
    try:
        import subprocess as sp
        out = sp.run(["ollama", "list"], capture_output=True, text=True, timeout=20).stdout
        print("  ollama: " + ("✅ " + out.strip().splitlines()[0] if out.strip() else "❌ 无模型"))
    except Exception as e:
        print(f"  ollama: ❌ {str(e)[:80]}")
    return True


RUNNERS = {"plan": stage_plan, "lint": stage_lint, "keys": stage_keys, "anim": stage_anim,
           "sound": stage_sound,
           "cut": stage_cut, "review": stage_review, "verify": stage_verify, "pack": stage_pack,
           "doctor": stage_doctor}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--stage", default="all", help="阶段名或 all：" + "/".join(STAGES) + "/review/doctor")
    ap.add_argument("--provider", default="cloud", choices=["cloud", "local"],
                    help="生成后端：cloud=小云雀（默认，按积分）/ local=本地 ComfyUI（0 积分，需显式指定）")
    ap.add_argument("--confirm", action="store_true", help="确认付费生成（cloud 模式下 keys/anim 必须）")
    ap.add_argument("--dry-run", action="store_true", help="只打印计划，不提交任何任务")
    ap.add_argument("--shots", default="", help="只处理指定镜号，逗号分隔")
    # 本地后端参数（仅 --provider local 时生效）
    ap.add_argument("--local-size", type=int, default=512, help="本地生图边长（MPS 上 1024 会溢出）")
    ap.add_argument("--local-ratio", default="9:16", choices=["9:16", "1:1"], help="本地生图比例")
    ap.add_argument("--local-denoise", type=float, default=0.6, help="本地 img2img 的 denoise")
    ap.add_argument("--local-init", default="scene", choices=["scene", "ref"],
                    help="本地 img2img 起点：scene=同场景已有关键帧（默认）/ ref=角色设定表（会继承白底）")
    ap.add_argument("--local-vw", type=int, default=512, help="本地生视频宽（须为 16 的倍数）")
    ap.add_argument("--local-vh", type=int, default=896, help="本地生视频高（9:16 用 512x896）")
    ap.add_argument("--local-frames", type=int, default=61, help="本地生视频帧数")
    ap.add_argument("--local-steps", type=int, default=24, help="本地生视频步数（调高增加细节与动作）")
    ap.add_argument("--local-fps", type=int, default=24, help="本地生视频帧率（16→24 动作更顺）")
    ap.add_argument("--local-cfg", type=float, default=4.0, help="本地生视频 CFG（3→4 提高动作服从度）")
    ap.add_argument("--local-lora", default="ltx-2.3-22b-distilled-lora-1.1_fro90_ceil72_condsafe.safetensors",
                    help="本地生视频用的蒸馏 LoRA")
    ap.add_argument("--local-lora-strength", type=float, default=0.5, help="本地 LoRA 强度（0.8→0.5 减弱压制，恢复动作量）")
    a = ap.parse_args()

    root = ep_root(a.episode)
    if not os.path.isdir(root):
        sys.exit(f"集不存在: {root}")
    a.shots = [x.strip().upper() for x in a.shots.split(",") if x.strip()]
    stages = list(STAGES) if a.stage == "all" else [a.stage]
    for s in stages:
        if s not in RUNNERS:
            sys.exit(f"未知阶段: {s}")
        if s in LOCAL_STAGES and not provider_is_local(a):
            sys.exit(f"阶段 {s} 使用本地模型（ollama），需显式指定 --provider local；"
                     f"默认链路不会调用本地能力。")
    a.stages = stages

    meta = episode_meta(root)
    for s in stages:
        print(f"\n=== [{s}] {os.path.basename(root)} | provider={a.provider} ===")
        ok = RUNNERS[s](root, a, meta)
        if not ok and s in ("keys", "anim"):
            print(f"[pipeline] {s} 未执行后续步骤（需要确认、预算不足或本地后端不可用）")
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
