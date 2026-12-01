"""本地视觉模型预筛（0 积分，ollama + qwen3.5 视觉模型）。

只在用户明确要求用本地模型时调用；不参与云端流水线的默认路径。

实测要点（2026-11-30）：
- 必须走 ollama HTTP API 传图（CLI 无 --image 参数）；不传图做的"测试"是模型在瞎猜，结论无效
- 回答稳定可解析：问"有几只"返回数字、问"四脚还是直立"返回关键词
- 单次 5–14 秒；每镜 2–4 问，一集约 5–10 分钟
- 只做"硬伤预筛"，不做通过/不通过��最终裁决
"""
import base64
import json
import os
import re
import time
import urllib.request

OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
MODEL = os.environ.get("OLLAMA_VISION", "lukey03/qwen3.5-9b-abliterated-vision:latest")

# 每镜按出场角色挑选要查的项；expect 是"应该是什么"
CHECKS = {
    "cat": [
        {"id": "cat_posture", "q": "图中的猫是四脚着地还是像人一样直立站立？只回答'四脚'或'直立'。",
         "expect": "四脚", "kind": "kw"},
        {"id": "cat_count", "q": "画面里有几只猫？只回答一个数字。", "expect": 1, "kind": "int"},
        {"id": "cat_color", "q": "图中的猫的毛色是什么？只回答颜色，例如'橘色'或'灰色'。",
         "expect_any": ["橘色", "橙"], "kind": "kw_any"},
        # 实战抓到过：扩散模型给猫加橙色翅膀状结构，"no extra limbs" 不足以阻止
        {"id": "cat_extra_limbs", "q": "图中的猫身上有多余的翅膀、羽翼或多余的四肢吗？只回答'没有'或'有多余'。",
         "expect": "没有", "kind": "kw"},
    ],
    "parrot": [
        {"id": "parrot_count", "q": "画面里有几只鹦鹉？只回答一个数字。", "expect": 1, "kind": "int"},
        {"id": "parrot_wings", "q": "鹦鹉的翅膀是羽毛翅膀还是像人的手？只回答'羽毛'或'手'。",
         "expect": "羽毛", "kind": "kw"},
        {"id": "parrot_color", "q": "图中的鹦鹉是什么颜色的羽毛？只回答颜色，例如'灰色'或'绿色'。",
         "expect_any": ["灰"], "kind": "kw_any"},
    ],
    "wolf": [
        {"id": "wolf_count", "q": "画面里有几只狼？只回答一个数字，没有就说0。", "expect": 1, "kind": "int"},
    ],
}


def ask(image_path, question, model=None, timeout=240):
    """问一句，返回模型原始回答。"""
    model = model or MODEL   # 显式传 None 不能覆盖默认模型，否则 ollama 报 404
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    payload = {"model": model, "prompt": question, "images": [b64], "stream": False,
               "think": False, "options": {"temperature": 0}}
    req = urllib.request.Request(OLLAMA + "/api/generate", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode()).get("response", "").strip()


def parse_answer(answer, kind):
    if kind == "int":
        m = re.search(r"\d+", answer)
        return int(m.group()) if m else None
    if kind == "kw":
        return answer.strip()
    return answer.strip()


def judge(check, answer):
    """按检查项判定这一问是否通过。"""
    if answer is None:
        return False, "无法解析回答"
    val = parse_answer(answer, check["kind"])
    if check["kind"] == "int":
        ok = (val == check["expect"])
        return ok, f"期望 {check['expect']}，实际 {val}"
    if check["kind"] == "kw":
        ok = check["expect"] in val
        return ok, f"期望含'{check['expect']}'，回答'{val}'"
    if check["kind"] == "kw_any":
        ok = any(k in val for k in check.get("expect_any", []))
        return ok, f"期望含任一{check.get('expect_any')}，回答'{val}'"
    return False, "未知判定类型"


REV = {"cat": "A", "parrot": "B", "wolf": "C"}


def review_shot(image_path, cast_keys, model=MODEL):
    """审一镜：按出场角色跑对应检查项。"""
    rows = []
    for key in cast_keys:
        for c in CHECKS.get(key, []):
            try:
                ans = ask(image_path, c["q"], model=model)
            except Exception as e:
                rows.append({"id": c["id"], "answer": "", "ok": False,
                             "reason": f"调用失败: {str(e)[:80]}"})
                continue
            ok, reason = judge(c, ans)
            rows.append({"id": c["id"], "answer": ans, "ok": bool(ok), "reason": reason})
    return rows


def review_episode(episode_root, shots, image_dir="keyframes", cast_map=None, model=MODEL,
                   only=None, log=print):
    """审整集，输出 review-report.json。"""
    rows_all = []
    for s in shots:
        sid = s["shot_id"]
        if only and sid not in only:
            continue
        img = os.path.join(episode_root, image_dir, f"{sid}.png")
        if not os.path.exists(img):
            for ext in (".webp", ".jpg", ".png"):
                cand = os.path.join(episode_root, image_dir, f"{sid}{ext}")
                if os.path.exists(cand):
                    img = cand
                    break
        if not os.path.exists(img):
            rows_all.append({"shot_id": sid, "ok": False, "rows": [{"id": "file", "ok": False,
                           "reason": "缺关键帧"}]})
            continue
        cast_keys = [c for c in (cast_map or {}).get(sid, []) if c in CHECKS]
        t0 = time.time()
        rows = review_shot(img, cast_keys, model=model)
        ok = all(r["ok"] for r in rows) if rows else True
        rows_all.append({"shot_id": sid, "image": os.path.relpath(img, episode_root),
                         "ok": ok, "rows": rows, "seconds": round(time.time() - t0, 1)})
        log(f"[review] {sid} {'✅' if ok else '⚠️ 可疑'} ({time.time()-t0:.0f}s)")
    suspect = [r["shot_id"] for r in rows_all if not r["ok"]]
    report = {"model": model, "shots": rows_all, "suspect": suspect,
              "pass": not suspect, "policy": "预筛：只标可疑，最终由人工裁决"}
    out = os.path.join(episode_root, "review-report.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return report
