#!/usr/bin/env python3
"""把旧版 build_mix.py 里内联的音效计划抽成数据文件 audio_cues.json。

用途：P2 声明式改造的一次性迁移工具。把"代码里的 cue 调用"变成"数据里的 cue 条目"，
之后每集新增/调整音效只改 JSON，不再改脚本。

用法:
  python3 tools/migrate_cueplan.py episodes/E002-forest/scripts/build_mix.py \
      --out episodes/E002-forest/audio_cues.json
"""
import argparse
import ast
import json
import os


def const(node):
    if isinstance(node, ast.Constant):
        v = node.value
        if isinstance(v, bool):
            return v
        if isinstance(v, (int, float)):
            return float(v) if isinstance(v, float) else v
        return v
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -const(node.operand)
    raise ValueError(f"不是常量: {ast.dump(node)}")


def source_name(node):
    """mixkit("x") / local("x") → (x, "mixkit"|"local")"""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        return const(node.args[0]), node.func.id
    raise ValueError(f"不是素材调用: {ast.dump(node)}")


def shot_and_offset(node):
    """T["S001"] + 0.2 → ("S001", 0.2)；T["S001"] → ("S001", 0.0)"""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = node.left
        right = const(node.right)
    else:
        left, right = node, 0.0
    if isinstance(left, ast.Subscript) and isinstance(left.value, ast.Name) and left.value.id == "T":
        return const(left.slice), float(right)
    raise ValueError(f"不是镜号表达式: {ast.dump(node)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", required=True)
    ap.add_argument("--bgm", default="audio/bgm-xiaokuan.mp3")
    ap.add_argument("--bgm-gain", type=float, default=-19)
    ap.add_argument("--j-cut", type=float, default=0.22)
    a = ap.parse_args()

    tree = ast.parse(open(a.script, encoding="utf-8").read())
    beds, cues = [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.List):
            for el in node.value.elts:
                if isinstance(el, ast.Tuple) and len(el.elts) >= 6:
                    name, src = source_name(el.elts[0])
                    beds.append({"name": name, "source": src,
                                 "from_s": const(el.elts[1]), "to_s": const(el.elts[2]),
                                 "gain_db": const(el.elts[3]),
                                 "fade_in_s": const(el.elts[4]), "fade_out_s": const(el.elts[5]),
                                 "loop": bool(const(el.elts[6])) if len(el.elts) > 6 else False})
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "cue":
            name, src = source_name(node.args[0])
            shot, off = shot_and_offset(node.args[1])
            gain = const(node.args[2])
            note = ""
            for kw in node.keywords:
                if kw.arg == "note":
                    note = const(kw.value)
            cues.append({"name": name, "source": src, "shot": shot,
                         "offset_s": off, "gain_db": gain, "note": note})

    plan = {
        "sources": {"mixkit": "audio/sfx_mixkit", "local": "audio/sfx"},
        "bgm": {"path": a.bgm, "gain_db": a.bgm_gain},
        "j_cut_s": a.j_cut,
        "beds": beds,
        "cues": cues,
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)
    print(f"[ok] {a.out}：{len(beds)} 条环境底噪，{len(cues)} 条卡点音效")


if __name__ == "__main__":
    main()
