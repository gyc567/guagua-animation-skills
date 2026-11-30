#!/usr/bin/env python3
"""把 prompts.py 里的提示词库迁成数据文件 prompts.json（并把角色描述块写进 characters.json）。

用法: python3 tools/migrate_prompts.py episodes/E002-forest/scripts/prompts.py --episode episodes/E002-forest
"""
import argparse
import ast
import json
import os


SYMBOLS = {}


def const(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -const(node.operand)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return const(node.left) + const(node.right)
    if isinstance(node, ast.Name):
        if node.id in SYMBOLS:
            return SYMBOLS[node.id]
        raise ValueError(f"未解析的符号: {node.id}")
    raise ValueError(ast.dump(node))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--episode", required=True)
    a = ap.parse_args()

    tree = ast.parse(open(a.script, encoding="utf-8").read())
    style, chars, prompts, refs_map = "", {}, {}, {}
    # 第一遍：收集简单字符串常量（供正文里的 CAT/PARROT/WOLF 引用）
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                SYMBOLS[node.targets[0].id] = const(node.value)
            except Exception:
                pass
    for node in tree.body:
        if isinstance(node, ast.Assign):
            name = node.targets[0].id
            if name == "STYLE":
                style = const(node.value)
            elif name in ("CAT", "PARROT", "WOLF"):
                chars[name.lower()] = const(node.value)
            elif name == "PROMPTS":
                for k, v in zip(node.value.keys, node.value.values):
                    sid = const(k)
                    refs = [const(x) for x in v.elts[0].elts]
                    body = const(v.elts[1])
                    prompts[sid] = {"refs": refs, "body": body}
            elif name == "REFS":
                for k, v in zip(node.value.keys, node.value.values):
                    refs_map[const(k)] = const(v)

    out = {"style": style, "character_text": chars, "refs": refs_map, "shots": prompts}
    path = os.path.join(a.episode, "prompts.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"[ok] {path}：{len(prompts)} 镜提示词，{len(chars)} 个角色描述块")

    # 角色英文描述写进 characters.json 的 prompt_text
    cp = os.path.join(a.episode, "characters.json")
    cj = json.load(open(cp, encoding="utf-8"))
    mapping = {"A": "cat", "B": "parrot", "C": "wolf"}
    for c in cj.get("characters", []):
        key = mapping.get(c.get("id"))
        if key and key in chars:
            c["prompt_text"] = chars[key]
    with open(cp, "w", encoding="utf-8") as f:
        json.dump(cj, f, ensure_ascii=False, indent=2)
    print(f"[ok] {cp}：已写入角色 prompt_text")


if __name__ == "__main__":
    main()
