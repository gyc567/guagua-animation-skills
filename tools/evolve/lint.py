"""机检入口：生成前后都能跑，FAIL 直接挡住提交。

用法（命令行）：
  python3 tools/evolve/lint.py --episode E003-nightmarket
  python3 tools/evolve/lint.py --episode E003-nightmarket --params '{"local_vw":512}'

也作为库用：
  from evolve import lint
  findings = lint.check(root, params={...})
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evolve import ledger, rules  # noqa: E402

LEVEL_ORDER = {"FAIL": 0, "WARN": 1, "INFO": 2}


def _load(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def attempts_path(root):
    return os.path.join(root, "attempts.json")


def load_attempts(root):
    return _load(attempts_path(root), {}) or {}


def bump_attempt(root, shot_id, note=""):
    """兼容旧调用。只加次数，不算失败。失败必须走 record_outcome。"""
    return record_outcome(root, shot_id, note or "gen", "submitted")["count"]


def record_outcome(root, shot_id, stage, result, cause="", seen="", cost=0, prompt=""):
    """记一次抽卡的结果。只有 result=failed 才计入熔断。"""
    a = load_attempts(root)
    rec = a.get(shot_id) or {"count": 0, "failed": 0, "history": []}
    if not isinstance(rec, dict):
        rec = {"count": int(rec), "failed": 0, "history": []}
    rec["count"] = int(rec.get("count", 0)) + 1
    if result == "failed":
        rec["failed"] = int(rec.get("failed", 0)) + 1
    rec.setdefault("history", []).append({
        "stage": stage,
        "result": result,
        "cause": cause,
        "seen": (seen or "")[:300],
        "cost": cost,
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    })
    a[shot_id] = rec
    os.makedirs(root, exist_ok=True)
    with open(attempts_path(root), "w", encoding="utf-8") as f:
        json.dump(a, f, ensure_ascii=False, indent=2)
    if result in ("failed", "passed"):
        try:
            from evolve import hub
            hub.record_attempt({
                "shot": f"{os.path.basename(root)}-{shot_id}",
                "project": "guagua-animation-skills",
                "channel": "local" if cost == 0 else "cloud",
                "geometry": "ltx-i2v-首帧",
                "prompt": prompt,
                "result": result,
                "cause": cause or "unknown",
                "cost": cost,
                "seen": seen,
            })
        except Exception as exc:
            print(f"[lint] 中枢记账失败（本集账本已写入）：{exc}")
    return rec


def build_ctx(root, params=None, decided_by_vlm_only=False):
    return {
        "root": root,
        "prompts": _load(os.path.join(root, "prompts.json"), {}) or {},
        "video_prompts": _load(os.path.join(root, "video_prompts.json"), {}) or {},
        "shots": (_load(os.path.join(root, "shots.json"), {}) or {}).get("shots", []),
        "characters": _load(os.path.join(root, "characters.json"), {}) or {},
        "episode": _load(os.path.join(root, "episode.json"), {}) or {},
        "attempts": load_attempts(root),
        "blocked_prompts": _load(os.path.join(root, "blocked_prompts.json"), {}) or {},
        "params": params or {},
        "decided_by_vlm_only": decided_by_vlm_only,
    }


def check(root, params=None, decided_by_vlm_only=False):
    ctx = build_ctx(root, params, decided_by_vlm_only)
    return rules.run(ctx)


def log_failures(root, items, scope="qc", title_fmt="{sid} 质检未过", rule=None, confirmed=False):
    """把失败项写进经验账本（去重）。

    默认 candidate。9B 预筛和动作阈值都不是人眼，写进 active 会把误报变成铁律
    （L014–L016 就是这样来的，已作废）。
    """
    ids = []
    for it in items:
        sid = it.get("shot_id", "?")
        ids.append(ledger.add(
            scope=scope,
            title=title_fmt.format(sid=sid),
            evidence=f"{it.get('kind','')} {it.get('detail','')}".strip()[:300],
            cause=it.get("cause", ""),
            avoid=it.get("avoid", ""),
            do=it.get("do", ""),
            rule=rule,
            status="active" if confirmed else "candidate"))
    return ids


def report(findings, as_json=False):
    if as_json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
        return
    if not findings:
        print("✅ 机检通过：无告警")
        return
    findings = sorted(findings, key=lambda f: LEVEL_ORDER.get(f.get("rule", "") and
                      next((r["level"] for r in rules.RULES if r["id"] == f["rule"]), "INFO"), 1))
    for f in findings:
        lvl = next((r["level"] for r in rules.RULES if r["id"] == f.get("rule")), "INFO")
        print(f"[{lvl:<4}] {f.get('rule')}  {f.get('where')}\n        {f.get('message')}\n        → {f.get('fix')}")
    n_fail = sum(1 for f in findings
                 if next((r["level"] for r in rules.RULES if r["id"] == f.get("rule")), "INFO") == "FAIL")
    print(f"\n共 {len(findings)} 条：FAIL {n_fail}，其他 {len(findings)-n_fail}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--params", default="", help="参数字面量 JSON")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="有 FAIL 时以非零码退出")
    a = ap.parse_args()
    repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    root = os.path.join(repo, "episodes", a.episode)
    if not os.path.isdir(root):
        sys.exit(f"集不存在: {root}")
    params = json.loads(a.params) if a.params else {}
    findings = check(root, params)
    report(findings, a.json)
    if a.strict and any(
            next((r["level"] for r in rules.RULES if r["id"] == f.get("rule")), "INFO") == "FAIL"
            for f in findings):
        sys.exit(2)


if __name__ == "__main__":
    main()
