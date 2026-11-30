"""提示词渲染：数据（prompts.json + characters.json）→ 最终提示词。

风格锚点与角色描述块是全片共用的；逐镜只写差异部分（body）。
这样换集只改数据，改提示词规则只改 characters.json / prompts.json。
"""
import json
import os


def load_plan(episode_root):
    """读 prompts.json，返回 (style, refs_map, shot_prompts)。"""
    p = os.path.join(episode_root, "prompts.json")
    if not os.path.exists(p):
        return None, None, None
    d = json.load(open(p, encoding="utf-8"))
    return d.get("style", ""), d.get("character_text", {}), d.get("shots", {})


def character_blocks(episode_root):
    """从 characters.json 取每个角色的英文提示词描述（prompt_text 字段）。"""
    p = os.path.join(episode_root, "characters.json")
    d = json.load(open(p, encoding="utf-8"))
    blocks = {}
    for c in d.get("characters", []):
        if c.get("prompt_text"):
            blocks[c["name"]] = c["prompt_text"]
        elif c.get("id"):
            blocks[c.get("id", "")] = c.get("prompt_text", "")
    return blocks


def render(episode_root, shot_id, refs=None, body=None, style=None, char_text=None):
    """合成最终提示词。refs 是参考图键（如 cat/parrot/wolf），char_text 是角色名→描述。"""
    plan_style, plan_chars, plan_shots = load_plan(episode_root)
    style = style if style is not None else (plan_style or "")
    char_text = char_text if char_text is not None else (plan_chars or {})
    shot = plan_shots.get(shot_id, {})
    if body is None:
        body = shot.get("body", "")
    if refs is None:
        refs = shot.get("refs", [])
    blocks = []
    for r in refs:
        t = char_text.get(r)
        if t:
            blocks.append(t)
    # 支持 {CAT}/{PARROT}/{WOLF} 占位符，避免逐镜重复整段角色描述
    for key, label in (("cat", "{CAT}"), ("parrot", "{PARROT}"), ("wolf", "{WOLF}")):
        if char_text.get(key):
            body = body.replace(label, char_text[key])
    parts = [style] + blocks + ([body] if body else [])
    return "\n\n".join(p for p in parts if p)


def ref_paths(episode_root, refs, ref_map):
    """把参考图键映射为真实文件路径。"""
    out = []
    for r in refs or []:
        rel = ref_map.get(r)
        if rel:
            p = os.path.join(episode_root, rel)
            if os.path.exists(p):
                out.append(p)
    return out
