#!/usr/bin/env python3
"""小云雀生成预算预检。

在提交任何付费生成之前，先算清楚这一集要花多少积分、当前余额能覆盖多少镜头、
该用哪个档位，避免"生成到第 16 镜发现积分不够"的断崖式失败。

用法:
  # 用 CLI 里的真实余额
  python3 tools/xyq_preflight.py --shots episodes/E002-forest/shots.json

  # 指定余额与档位，评估能否覆盖全片
  python3 tools/xyq_preflight.py --shots episodes/E002-forest/shots.json --balance 471 --tier mini

  # 指定 money shot（优先保这些镜头的高档位）
  python3 tools/xyq_preflight.py --shots episodes/E002-forest/shots.json --balance 471 \
      --tier mini --money-shots S008,S012,S017

  # 把某些镜头当作静态兜底（不出视频）
  python3 tools/xyq_preflight.py --shots episodes/E002-forest/shots.json --static S009,S010,S014,S019
"""
import argparse
import json
import os
import subprocess
import sys

# 2026-11-29 小云雀 CLI 实测单价：积分/秒（4 秒片的整条成本 = 单价 × 生成秒数）
PRICE_PER_SEC = {
    "mini": 4.0,          # Seedance 2.0 Mini 体验版
    "seedance480": 12.0,  # Seedance 2.5 480p
    "wan": 14.0,          # Wan 3.0
    "seedance720": 20.0,  # Seedance 2.5 720p
}
TIER_LABEL = {
    "mini": "Seedance 2.0 Mini 体验版",
    "seedance480": "Seedance 2.5 480p",
    "wan": "Wan 3.0",
    "seedance720": "Seedance 2.5 720p",
}
MIN_CLIP_SEC = 4      # 视频工具最短生成 4 秒
IMAGE_COST_EACH = 3.0  # 关键帧约 3 积分/张


def cli_balance():
    try:
        npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        cli = os.path.join(npm_root, "@pippit-dev/cli/bin/pippit-tool-cli")
        p = subprocess.run([cli, "get-credit-balance"], capture_output=True, text=True, timeout=60)
        raw = p.stdout.strip()
        i = raw.find("{")
        if i >= 0:
            return float(json.loads(raw[i:]).get("total_remain_amount", 0))
    except Exception as e:
        print(f"[warn] 读取余额失败（{e}），请用 --balance 指定", file=sys.stderr)
    return None


def split_ids(text):
    return [x.strip().upper() for x in (text or "").split(",") if x.strip()]


def analyze(shots, static_ids):
    """拆成视频镜头与静态兜底镜头，并算出实际需要生成的秒数。"""
    static = set(static_ids)
    video, still = [], []
    for s in shots:
        sid = s["shot_id"]
        dur = float(s.get("duration_s", 0))
        gen = max(MIN_CLIP_SEC, dur)
        if sid in static or s.get("static_ok"):
            still.append((sid, dur))
        else:
            video.append((sid, dur, gen))
    return video, still


def cost_of(video, tier, money_ids=(), money_tier="seedance720"):
    total = 0.0
    lines = []
    for sid, dur, gen in video:
        t = money_tier if sid in money_ids else tier
        c = PRICE_PER_SEC[t] * gen
        total += c
        lines.append((sid, dur, gen, t, c))
    return total, lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", required=True, help="shots.json 路径")
    ap.add_argument("--balance", type=float, help="当前积分余额（不填则查 CLI）")
    ap.add_argument("--tier", default="mini", choices=list(PRICE_PER_SEC), help="基础档位")
    ap.add_argument("--money-shots", default="", help="用高档位生成的镜号，逗号分隔")
    ap.add_argument("--money-tier", default="seedance720", choices=list(PRICE_PER_SEC))
    ap.add_argument("--static", default="", help="当作静态兜底、不出视频的镜号")
    ap.add_argument("--no-images", action="store_true", help="不计关键帧成本")
    ap.add_argument("--detail", action="store_true", help="打印逐镜成本")
    a = ap.parse_args()

    shots = json.load(open(a.shots, encoding="utf-8"))["shots"]
    balance = a.balance if a.balance is not None else cli_balance()
    if balance is None:
        sys.exit("无法获取余额，请用 --balance 指定")

    video, still = analyze(shots, split_ids(a.static))
    money = set(split_ids(a.money_shots))
    total_gen_sec = sum(g for _, _, g in video)
    img_cost = 0.0 if a.no_images else IMAGE_COST_EACH * len(shots)

    print(f"片单：{len(shots)} 镜 | 计划出视频 {len(video)} 镜（生成 {total_gen_sec:.0f} 秒）"
          f" | 静态兜底 {len(still)} 镜：{', '.join(s for s, _ in still) or '无'}")
    print(f"余额：{balance:.0f} 积分\n")

    print("档位对比（含关键帧成本）：")
    for tier in ("mini", "seedance480", "wan", "seedance720"):
        c, _ = cost_of(video, tier, money, a.money_tier)
        c += img_cost
        flag = "✅ 可覆盖全片" if c <= balance else "❌ 余额不足"
        print(f"  {TIER_LABEL[tier]:<26} {c:>7.0f} 分   {flag}")

    base_cost, lines = cost_of(video, a.tier, money, a.money_tier)
    total = base_cost + img_cost
    print(f"\n按 --tier {TIER_LABEL[a.tier]} 的片单成本：视频 {base_cost:.0f} 分"
          + (f" + 关键帧 {img_cost:.0f} 分" if img_cost else "")
          + f" = {total:.0f} 分")

    if total > balance:
        need = total - balance
        per_clip = PRICE_PER_SEC[a.tier] * MIN_CLIP_SEC
        print(f"\n缺口 {need:.0f} 分。可选方案：")
        print(f"  a) 少出视频镜头：每镜省约 {per_clip:.0f} 分，当前最多可少出 {int(need // per_clip)} 镜")
        print("  b) 把部分镜头改为静态兜底（0 分，用已审核关键帧）")
        cheapest = min(PRICE_PER_SEC, key=lambda k: PRICE_PER_SEC[k])
        if a.tier != cheapest:
            print(f"  c) 换更便宜的档位（{TIER_LABEL[cheapest]}）")
        else:
            print(f"  c) 当前已是最低档位（{TIER_LABEL[a.tier]}），只能减少镜头数或等下次充值")
    else:
        print(f"\n剩余 {balance - total:.0f} 分，可用于升级 money shot 或下一集。")

    if a.detail:
        print("\n逐镜成本：")
        for sid, dur, gen, tier, c in lines:
            print(f"  {sid}  成片 {dur:.0f}s  生成 {gen:.0f}s  {TIER_LABEL[tier]:<24} {c:>6.0f} 分")


if __name__ == "__main__":
    main()
