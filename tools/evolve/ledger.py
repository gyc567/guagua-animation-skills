"""经验账本（append-only）。

每条经验 = 一次亲眼见过的失败 + 根因 + 下次的避免/做法。
账本是"记忆"，rules.py 是"肌肉"，lint.py 是"反射"。

字段：
  id        递增编号 L001…
  created   日期
  scope     环节：prompt / asset / param / qc / repo / cost
  status    active / retired
  title     一句话说清是什么坑
  evidence  证据（错误信息、帧号、文件路径、实测数字）
  cause     根因
  avoid     下次怎么避免
  do        下次该怎么做
  rule      对应的机检规则 id（若有）
"""
import json
import os
import time

LEDGER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "lessons.jsonl")


def _path():
    return LEDGER


def load():
    p = _path()
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def next_id():
    ids = [l.get("id", "") for l in load()]
    nums = [int(i[1:]) for i in ids if i.startswith("L") and i[1:].isdigit()]
    return f"L{(max(nums) + 1) if nums else 1:03d}"


def add(scope, title, evidence="", cause="", avoid="", do="", rule=None,
        status="active", created=None, dedupe=True, detect=None, cause_tag=None):
    """记一条经验。已有同 scope+title 的 active/candidate 记录则不重复写。

    status 默认 active 只留给已经有规则、并且人眼确认过的坑。
    机器初筛（9B、动作阈值）必须传 status='candidate'，否则误报会变成铁律。
    """
    if dedupe:
        for l in load():
            if l.get("scope") == scope and l.get("title") == title and l.get("status") in ("active", "candidate"):
                return l["id"]
    rec = {
        "id": next_id(),
        "created": created or time.strftime("%Y-%m-%d"),
        "scope": scope,
        "status": status,
        "title": title,
        "evidence": evidence,
        "cause": cause,
        "avoid": avoid,
        "do": do,
        "rule": rule,
    }
    if detect:
        rec["detect"] = detect
    if cause_tag:
        rec["cause_tag"] = cause_tag
    with open(_path(), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    if status == "active":
        try:
            from evolve import hub
            hub.sync_lesson(rec)
        except Exception as exc:
            print(f"[ledger] 中枢同步失败（本地账本已写入）：{exc}")
    return rec["id"]


def by_scope(scope=None):
    return [l for l in load() if (scope is None or l.get("scope") == scope)]


def stats():
    items = load()
    active = [i for i in items if i.get("status") == "active"]
    bysc = {}
    for i in active:
        bysc.setdefault(i.get("scope", "?"), []).append(i)
    return {"total": len(items), "active": len(active), "by_scope": bysc}


def has_failure(scope, key):
    """某个失败特征是否已在账本里出现过（用于"同一坑别踩两次"）。"""
    for l in load():
        if l.get("status") != "active":
            continue
        blob = " ".join(str(l.get(k, "")) for k in ("title", "evidence", "cause"))
        if key.lower() in blob.lower():
            return l
    return None
