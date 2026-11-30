"""分镜与提示词的数据一致性校验（共享，不依赖任何本地运行时）。

角色声明有三处、描述的是同一件事，必须互相对齐：
- shots.json 的 cast      分镜声明这一镜有哪些角色
- prompts.json 的 subjects 画面里实际应该出现的角色
- prompts.json 的 refs     喂给模型的参考图（道具镜也会喂参考图保画风，允许与 subjects 不同）
"""
import json
import os

REV = {"cat": "A", "parrot": "B", "wolf": "C"}


def cast_from_prompts(episode_root, prompts_file="prompts.json"):
    """从 prompts.json 的 subjects 推导每镜实际应有的角色。"""
    path = os.path.join(episode_root, prompts_file)
    if not os.path.exists(path):
        return {}
    data = json.load(open(path, encoding="utf-8"))
    out = {}
    for sid, sp in (data.get("shots") or {}).items():
        subjects = sp.get("subjects", sp.get("refs", []))
        out[sid] = list(subjects)
    return out


def check_cast_consistency(episode_root, shots, prompts_file="prompts.json"):
    """校验 shots.cast 与 prompts.subjects 是否一致；返回不一致清单。"""
    path = os.path.join(episode_root, prompts_file)
    if not os.path.exists(path):
        return {"pass": True, "issues": [], "note": "无 prompts.json"}
    data = json.load(open(path, encoding="utf-8"))["shots"]
    issues = []
    for s in shots:
        sid = s["shot_id"]
        sp = data.get(sid)
        if not sp:
            continue
        subjects = sp.get("subjects", sp.get("refs", []))
        want = sorted(REV[c] for c in subjects if c in REV)
        got = sorted(s.get("cast", []))
        if want != got:
            issues.append({"shot_id": sid, "shot_cast": got, "prompt_subjects": want})
    return {"pass": not issues, "issues": issues}
