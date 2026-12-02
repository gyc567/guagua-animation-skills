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

COUNT_CLAUSE = {
    "cat": "Exactly one orange tabby cat in the frame, no other animals.",
    "parrot": "Exactly one grey African grey parrot in the frame, no other animals.",
    "both": "Exactly one orange tabby cat and exactly one grey parrot in the frame, "
            "no other animals and no duplicates of either.",
    "none": "No characters in the frame, only the object.",
}


def count_clause(subjects):
    """按本镜实际出场角色生成数量约束。

    教训：把"一只猫一只鹦鹉"写进全局约束，会逼模型把本镜不该出现的角色也画出来
    （E003 实测 S014 帧内多出一只灰角色）。数量必须逐镜给。
    """
    subs = list(subjects or [])
    if "cat" in subs and "parrot" in subs:
        return COUNT_CLAUSE["both"]
    if "cat" in subs:
        return COUNT_CLAUSE["cat"]
    if "parrot" in subs:
        return COUNT_CLAUSE["parrot"]
    return COUNT_CLAUSE["none"]
