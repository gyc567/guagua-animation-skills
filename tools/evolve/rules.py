"""机检规则库：把经验变成"反射"。

每条规则对应账本里的一条或多条经验（lesson 字段），命中时直接告诉你：
哪里错了、违反了哪条经验、怎么改。FAIL 级别会阻断生成提交。

规则族：
  P* 提示词    A* 素材/参数    Q* 质检/抽卡    R* 仓库卫生    C* 成本
"""
import json
import os
import re

RULES = []


def rule(rid, level, scope, title, lesson, why):
    def deco(fn):
        RULES.append({"id": rid, "level": level, "scope": scope, "title": title,
                       "lesson": lesson, "why": why, "fn": fn})
        return fn
    return deco


def _findings(rid, where, message, fix):
    return [{"rule": rid, "where": where, "message": message, "fix": fix}]


def _failed_count(rec):
    """抽卡账本里只有失败次数参与熔断。提交次数本身不是失败。"""
    if isinstance(rec, dict):
        return int(rec.get("failed", 0) or 0)
    if isinstance(rec, int):
        return rec
    return 0


# ---------------- P：提示词 ----------------

@rule("P01", "FAIL", "prompt", "全局约束里写死角色数量会逼模型补画不存在的角色", "L-E003-01",
      "扩散模型会把'一只猫一只鹦鹉'当成必须同时出现的构图，缺哪只就补哪只")
def p01_global_count(ctx):
    c = (ctx.get("video_prompts") or {}).get("constraint", "")
    out = []
    if re.search(r"exactly one .*cat.*and.*exactly one .*parrot", c, re.I) or \
       re.search(r"one orange tabby cat and one grey parrot", c, re.I):
        out += _findings("P01", "video_prompts.constraint",
                         "全局约束出现硬性角色计数",
                         "把数量约束改成逐镜给（board.count_clause），全局只留形态与禁忌")
    return out


@rule("P02", "FAIL", "prompt", "缺少逐镜数量子句", "L-E003-01",
      "没有数量子句时模型可能画出多只角色")
def p02_missing_count(ctx):
    out = []
    prompts = ctx.get("prompts") or {}
    if not prompts:
        return out
    for sid, sp in prompts.get("shots", {}).items():
        if "subjects" not in sp:
            out += _findings("P02", f"prompts.shots.{sid}", "该镜没有 subjects 字段",
                             "补 subjects（画面里实际出现的角色），数量子句由它推导")
    return out


@rule("P03", "WARN", "prompt", "视频提示词过长", "L-EP001-02",
      "长提示词会把关键几何挤到中段，模型只读到前半")
def p03_too_long(ctx):
    out = []
    for sid, body in (ctx.get("video_prompts") or {}).get("shots", {}).items():
        n = len(body.split())
        if n > 120:
            out += _findings("P03", f"video_prompts.shots.{sid}", f"{n} 词，超过 120",
                             "压到 120 词以内，只写'什么在动、怎么动'")
    return out


@rule("P04", "WARN", "prompt", "同一条否定重复多次", "L-EP001-01",
      "重复否定无效，缺的是正向可画事实")
def p04_repeated_negation(ctx):
    out = []
    neg = re.compile(r"\b(no|never|without|not)\b[^.]{0,40}", re.I)
    for sid, body in (ctx.get("video_prompts") or {}).get("shots", {}).items():
        hits = [m.group(0).lower() for m in neg.finditer(body)]
        counts = {}
        for h in hits:
            key = " ".join(sorted(set(h.split()))[:3])
            counts[key] = counts.get(key, 0) + 1
        for key, c in counts.items():
            if c >= 3:
                out += _findings("P04", f"video_prompts.shots.{sid}",
                                 f"否定重复 {c} 次：'{key}'",
                                 "改成正向可画事实，或直接删掉这处否定")
    return out


@rule("P05", "FAIL", "prompt", "缺角色硬禁忌（猫不直立/猫无翅）", "L-E003-02",
      "本地模型给猫加过橙色翅膀状结构，no extra limbs 拦不住")
def p05_missing_taboo(ctx):
    c = (ctx.get("video_prompts") or {}).get("constraint", "").lower()
    out = []
    if "no wings" not in c:
        out += _findings("P05", "video_prompts.constraint", "缺 'cat has NO wings'",
                         "补一句：The cat has NO wings, NO feathers, no bird parts of any kind")
    if "four legs" not in c and "quadruped" not in c:
        out += _findings("P05", "video_prompts.constraint", "缺 '猫四足不直立'",
                         "补一句：stays a quadruped on four legs, never upright")
    return out


@rule("P06", "WARN", "prompt", "视频提示词没有可画的动作", "L-E003-03",
      "静态描述会让本地模型输出近似静帧（实测帧间差异均值仅 1.07）")
def p06_no_motion(ctx):
    out = []
    verbs = re.compile(
        r"\b(walk|trot|run|jump|bounce|fly|flap|spin|slide|spring|drop|rise|light|"
        r"pops|swing|lean|shake|sway|bob|scamper|hop|flutter|tumble|scramble|"
        r"waddle|teeter|dangle|wobble|dart|stretch|spring|swivel|zip|dim|droop|settle)\w*", re.I)
    for sid, body in (ctx.get("video_prompts") or {}).get("shots", {}).items():
        if not verbs.search(body):
            out += _findings("P06", f"video_prompts.shots.{sid}", "没有可画的动作动词",
                             "写清楚'什么在动、往哪动、多快'，例如 trots forward with bounding steps")
    return out


# ---------------- A：素材与参数 ----------------

@rule("A01", "FAIL", "param", "MPS 上不能加载 fp8 扩散权重", "L-WAN-01",
      "fp8 权重在 MPS 会报 Float8_e4m3fn 无法转换，任务直接失败")
def a01_fp8(ctx):
    out = []
    for k, v in (ctx.get("params") or {}).items():
        if isinstance(v, str) and "fp8" in v.lower() and "e4m3fn" in v.lower():
            out += _findings("A01", f"params.{k}", f"{v}",
                             "用 GGUF Q4 / bf16 权重（MPS 只认得这些）")
    return out


@rule("A02", "FAIL", "param", "尺寸必须是 16 的倍数", "L-MPS-01",
      "MPS 上非整除尺寸会在 VAEDecode 报形状错误")
def a02_size_multiple(ctx):
    out = []
    for k in ("local_vw", "local_vh", "local_size"):
        v = (ctx.get("params") or {}).get(k)
        if isinstance(v, int) and v % 16:
            out += _findings("A02", f"params.{k}", f"{v} 不是 16 的倍数",
                             "取整到 16 的倍数")
    return out


@rule("A03", "FAIL", "param", "img2img 参考图必须先缩放到目标尺寸", "L-MPS-02",
      "参考图尺寸与 latent 不一致会在 MPS 上报形状错误")
def a03_ref_size(ctx):
    out = []
    if ctx.get("init_size") and ctx.get("target_size") and ctx["init_size"] != ctx["target_size"]:
        out += _findings("A03", "local img2img", f"参考图 {ctx['init_size']} ≠ 目标 {ctx['target_size']}",
                         "先用 ffmpeg scale+crop 把参考图缩放到目标尺寸再喂")
    return out


@rule("A04", "FAIL", "asset", "文本编码器必须是 biproj 版", "L-LTX-01",
      "普通 gemma fp4 会产生 3维/4维张量不匹配")
def a04_biproj(ctx):
    out = []
    te = (ctx.get("params") or {}).get("text_encoder", "")
    if te and "biproj" not in te.lower():
        out += _findings("A04", "params.text_encoder", te, "换成带 biproj 的 gemma 权重")
    return out


@rule("A05", "FAIL", "asset", "LTX 不能用 taeltx2_3 微型 VAE", "L-LTX-02",
      "维度 12≠24，直接崩")
def a05_vae(ctx):
    out = []
    vae = (ctx.get("params") or {}).get("vae", "")
    if vae and "taeltx" in vae.lower():
        out += _findings("A05", "params.vae", vae, "换 LTX23_video_vae_bf16")
    return out


@rule("A06", "FAIL", "param", "ComfyUI 不能带 --use-split-cross-attention", "L-H3-01",
      "该参数会让 MPS 在 attention_split 段错误并杀掉整个 ComfyUI 进程")
def a06_split_attn(ctx):
    out = []
    args = (ctx.get("params") or {}).get("comfy_args", "")
    if "--use-split-cross-attention" in str(args):
        out += _findings("A06", "params.comfy_args", "含 --use-split-cross-attention",
                         "去掉该参数；内存吃紧改用 --lowvram --reserve-vram 2.0")
    return out


# ---------------- Q：质检与抽卡 ----------------

@rule("Q01", "FAIL", "qc", "同一镜抽卡 3 次仍未过，应换方法而不是换词", "L-EP001-03",
      "用户说'重抽'通常是说方法不对，不是措辞不对")
def q01_retry_streak(ctx):
    out = []
    for sid, rec in (ctx.get("attempts") or {}).items():
        n = _failed_count(rec)
        if n >= 3:
            out += _findings("Q01", f"attempts.{sid}", f"已失败 {n} 次仍未通过",
                             "停止改词：换几何来源（参考帧/ControlNet/简笔草图）或换景别")
    return out


@rule("Q02", "FAIL", "qc", "不要用已经失败过的同一张参考图再抽", "L-EP001-04",
      "同一张图重复抽会重复同一个失败结构")
def q02_reuse_failed_ref(ctx):
    out = []
    for sid, ref in (ctx.get("failed_refs") or {}).items():
        cur = (ctx.get("current_refs") or {}).get(sid)
        if cur and cur == ref:
            out += _findings("Q02", f"attempts.{sid}", f"复用了失败参考图 {os.path.basename(cur)}",
                             "换参考图或改用两段 img2img（先换脸，再低 denoise 锁几何）")
    return out


@rule("Q03", "WARN", "qc", "本地 9B 视觉只能初筛，不能终审", "L-VLM-01",
      "实测同一批帧先说'悬空'后说'站在地上'，结论会翻转")
def q03_vlm_only(ctx):
    out = []
    if ctx.get("decided_by_vlm_only"):
        out += _findings("Q03", "验收结论", "只有 9B 视觉结论，没有人工看帧",
                         "自己看关键帧再定；'线是否水平'这类判断 9B 判不准")
    return out


# ---------------- R：仓库卫生 ----------------

@rule("R01", "FAIL", "repo", "关键 JSON 的顶层结构被改坏", "L-JSON-01",
      "曾两次把 shots.json 写成 list、episode.json 写成空文件")
def r01_json_shape(ctx):
    expect = {
        "shots.json": ["episode_id", "fps", "target_duration_s", "shots"],
        "episode.json": ["episode_id", "title"],
        "characters.json": ["version", "characters"],
        "prompts.json": ["style", "shots"],
        "audio_cues.json": ["sources", "cues"],
    }
    out = []
    root = ctx.get("root") or ""
    for fn, keys in expect.items():
        p = os.path.join(root, fn) if root else fn
        if not os.path.exists(p):
            continue
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception as e:
            out += _findings("R01", fn, f"无法解析：{e}", "从 git 恢复该文件")
            continue
        if not isinstance(d, dict):
            out += _findings("R01", fn, f"顶层是 {type(d).__name__}，应为 object",
                             "从 git 恢复该文件")
            continue
        miss = [k for k in keys if k not in d]
        if miss:
            out += _findings("R01", fn, f"缺顶层键 {miss}", "从 git 恢复后按正确结构改")
    return out


@rule("R02", "WARN", "repo", "同一参考图已被换过多次仍失败", "L-EP001-04",
      "反复换词不换几何来源是最常见的浪费")
def r02_same_ref(ctx):
    out = []
    for sid, rec in (ctx.get("attempts") or {}).items():
        n = _failed_count(rec)
        if n >= 2:
            out += _findings("R02", f"attempts.{sid}", f"该镜已失败 {n} 次",
                             "若仍不过：换几何来源（参考帧/ControlNet/简笔草图），而不是继续改词")
    return out


# ---------------- 本轮实测补上的反射 ----------------

_STATE_CHANGE = re.compile(
    r"\b(lights up|light up|go out|goes out|pops on|pop on|goes dark|one by one)\b",
    re.I,
)


@rule("P07", "WARN", "prompt", "图生视频演不了首帧里已经结束的状态", "L017",
      "S002 首帧灯已经全亮，提示词仍写 pop on，调高 cfg、降低 LoRA 后动作均值只从 1.07 到 1.82")
def p07_state_already_done(ctx):
    out = []
    for sid, body in (ctx.get("video_prompts") or {}).get("shots", {}).items():
        if _STATE_CHANGE.search(body or ""):
            out += _findings(
                "P07", f"video_prompts.shots.{sid}",
                "提示词在写亮起/熄灭/依次发生",
                "先看首帧。这件事已经发生完，就改成画面里还能动的东西（尾巴、灯笼摇、耳朵），或降级成静态运镜。不要为这句话再抽一次",
            )
    return out


@rule("A07", "WARN", "param", "蒸馏 LoRA 太强、CFG 太低会把动作压没", "L018",
      "cfg 3.0 + LoRA 0.8 时 S014 动作均值 7.54；cfg 4.0 + LoRA 0.5 时 11.10，且翅膀和多余角色消失")
def a07_motion_params(ctx):
    out = []
    params = ctx.get("params") or {}
    cfg = params.get("local_cfg")
    lora = params.get("local_lora_strength")
    if isinstance(cfg, (int, float)) and cfg < 3.5:
        out += _findings("A07", "params.local_cfg", f"cfg={cfg}",
                         "本地图生视频 cfg 用 4.0。3.0 配蒸馏 LoRA 会把动作压成微动")
    if isinstance(lora, (int, float)) and lora > 0.65:
        out += _findings("A07", "params.local_lora_strength", f"lora={lora}",
                         "cond_safe 蒸馏 LoRA 强度用 0.5，不要用 0.8")
    return out


@rule("Q05", "FAIL", "qc", "同一段提示词已经失败过，不许原样再抽", "L017",
      "失败不写下来，下次还会用同一段话再烧一轮")
def q05_blocked_prompt(ctx):
    import hashlib
    blocked = ctx.get("blocked_prompts") or {}
    out = []
    for sid, body in (ctx.get("video_prompts") or {}).get("shots", {}).items():
        digest = hashlib.sha256(" ".join((body or "").lower().split()).encode()).hexdigest()[:16]
        hit = blocked.get(digest)
        if hit:
            out += _findings("Q05", f"video_prompts.shots.{sid}",
                             f"这段提示词已经失败过：{hit.get('reason', '')[:120]}",
                             "改提示词或换首帧。原样再抽会被直接挡住")
    return out


def run(ctx):
    """跑全部规则，返回 findings 列表。"""
    out = []
    for r in RULES:
        try:
            out += r["fn"](ctx) or []
        except Exception as e:
            out.append({"rule": r["id"], "where": "lint", "message": f"规则执行异常：{e}", "fix": "修规则"})
    return out


def rule_index():
    return [{"id": r["id"], "level": r["level"], "scope": r["scope"], "title": r["title"],
             "lesson": r["lesson"], "why": r["why"]} for r in RULES]
