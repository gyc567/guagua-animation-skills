#!/usr/bin/env python3
"""经验账本命令行。

  python3 tools/lesson_log.py add --scope prompt --title "..." --evidence "..." --cause "..." \
      --avoid "..." --do "..." --rule P01
  python3 tools/lesson_log.py list [--scope qc]
  python3 tools/lesson_log.py stats
  python3 tools/lesson_log.py rules
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from evolve import ledger, rules  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add")
    a.add_argument("--scope", required=True,
                   choices=["prompt", "asset", "param", "qc", "repo", "cost"])
    a.add_argument("--title", required=True)
    a.add_argument("--evidence", default="")
    a.add_argument("--cause", default="")
    a.add_argument("--avoid", default="")
    a.add_argument("--do", default="")
    a.add_argument("--rule", default="")

    l = sub.add_parser("list")
    l.add_argument("--scope")

    sub.add_parser("stats")
    sub.add_parser("rules")
    a = ap.parse_args()

    if a.cmd == "add":
        i = ledger.add(a.scope, a.title, a.evidence, a.cause, a.avoid, a.do, a.rule or None)
        print(f"已记录 {i}")
    elif a.cmd == "list":
        for x in ledger.by_scope(a.scope):
            print(f"{x['id']} [{x['scope']}] {x['title']}")
            if x.get("avoid"):
                print(f"      避免：{x['avoid']}")
            if x.get("do"):
                print(f"      做法：{x['do']}")
    elif a.cmd == "stats":
        s = ledger.stats()
        print(f"总计 {s['total']} 条，active {s['active']} 条")
        for k, v in s["by_scope"].items():
            print(f"  {k:<8} {len(v)}")
    elif a.cmd == "rules":
        for r in rules.rule_index():
            print(f"{r['id']} [{r['level']:<4}] {r['title']}")
            print(f"      依据 {r['lesson']}：{r['why']}")


if __name__ == "__main__":
    main()
