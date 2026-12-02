"""把本仓库的教训同步到跨项目中枢 ~/.config/alma/skills/gen-evolve。

流水线自己的规则在 rules.py，出片前一定会跑。
中枢是别的项目出片前要查的那本账。只写在一边，另一边下次还会重踩。
"""
import importlib.util
from pathlib import Path

HUB_PY = Path.home() / ".config/alma/skills/gen-evolve/scripts/evolve.py"


def load():
    if not HUB_PY.exists():
        return None
    spec = importlib.util.spec_from_file_location("gen_evolve_hub", HUB_PY)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sync_lesson(rec):
    """active 教训追加到中枢。同 id 不重复写。"""
    if rec.get("status") != "active":
        return None
    mod = load()
    if mod is None:
        return None
    hid = "G" + str(rec.get("id", ""))
    if any(row.get("id") == hid for row in mod.load_lessons()):
        return hid
    payload = {
        "id": hid,
        "status": "active",
        "scope": rec.get("scope", "prompt"),
        "cause": rec.get("cause_tag") or "unknown",
        "title": rec.get("title", ""),
        "evidence": rec.get("evidence", ""),
        "avoid": rec.get("avoid", ""),
        "do": rec.get("do", ""),
        "project": "guagua-animation-skills",
        "lint_rule": rec.get("rule"),
    }
    if rec.get("detect"):
        payload["detect"] = rec["detect"]
    mod.record_lesson(payload)
    return hid


def record_attempt(job):
    mod = load()
    if mod is None:
        return None
    return mod.record_attempt(job)
