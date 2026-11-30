"""成本预算与台账。

价格表是实测值（2026-11-29），执行前必须重新探测，探测失败即拒绝提交。
"""
import json
import os
import subprocess
import time

# 实测单价：积分/秒（4 秒片的整条成本 = 单价 × 生成秒数）
PRICE_PER_SEC = {
    "mini": 4.0,           # Seedance 2.0 Mini 体验版（默认首选）
    "seedance480": 12.0,   # Seedance 2.5 480p
    "wan": 14.0,           # Wan 3.0
    "seedance720": 20.0,   # Seedance 2.5 720p
}
TIER_LABEL = {
    "mini": "Seedance 2.0 Mini 体验版",
    "seedance480": "Seedance 2.5 480p",
    "wan": "Wan 3.0",
    "seedance720": "Seedance 2.5 720p",
}
MIN_CLIP_SEC = 4
IMAGE_COST_EACH = 3.0
PRICE_STAMP = "2026-11-29"


def probe_prices():
    """重新探测当前模型列表与价格可用性。失败返回 None，调用方应拒绝提交。"""
    try:
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        cli = os.path.join(root, "@pippit-dev/cli/bin/pippit-tool-cli")
        p = subprocess.run([cli, "model", "list", "--type", "video", "--refresh"],
                           capture_output=True, text=True, timeout=90)
        raw = p.stdout.strip()
        i = raw.find("{")
        if i < 0:
            return None
        d = json.loads(raw[i:])
        names = [m.get("name", "") for m in d.get("models", [])]
        have = [t for t, label in TIER_LABEL.items()
                if any(label.split()[0].lower() in n.lower() for n in names)]
        return {"available": have, "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    except Exception:
        return None


def plan(shots, tier="mini", money_shots=(), static_shots=(), include_images=True,
         money_tier="seedance720"):
    """算出片单成本与覆盖范围。"""
    static = set(static_shots)
    money = set(money_shots)
    video_rows = []
    for s in shots:
        sid = s["shot_id"]
        if sid in static:
            continue
        dur = float(s.get("duration_s", 0))
        gen = max(MIN_CLIP_SEC, dur)
        t = money_tier if sid in money else tier
        video_rows.append({"shot_id": sid, "duration_s": dur, "generate_s": gen,
                           "tier": t, "cost": round(PRICE_PER_SEC[t] * gen, 1)})
    video_cost = sum(r["cost"] for r in video_rows)
    image_cost = IMAGE_COST_EACH * len(shots) if include_images else 0.0
    return {
        "tier": tier, "money_tier": money_tier,
        "video_shots": video_rows,
        "static_shots": sorted(static),
        "video_cost": round(video_cost, 1),
        "image_cost": round(image_cost, 1),
        "total_cost": round(video_cost + image_cost, 1),
        "generate_seconds": round(sum(r["generate_s"] for r in video_rows), 1),
        "price_stamp": PRICE_STAMP,
    }


def render_plan(plan_data, balance):
    lines = []
    lines.append(f"片单：视频 {len(plan_data['video_shots'])} 镜（生成 {plan_data['generate_seconds']:.0f} 秒）"
                 + (f"，静态兜底 {len(plan_data['static_shots'])} 镜" if plan_data["static_shots"] else ""))
    lines.append(f"成本：视频 {plan_data['video_cost']:.0f} 分 + 关键帧 {plan_data['image_cost']:.0f} 分"
                 f" = {plan_data['total_cost']:.0f} 分（价格基准 {plan_data['price_stamp']}）")
    if balance is not None:
        left = balance - plan_data["total_cost"]
        lines.append(f"余额 {balance:.0f} 分 → " + (f"剩余 {left:.0f} 分" if left >= 0 else f"缺口 {-left:.0f} 分"))
    return "\n".join(lines)


def ledger_path(episode_root):
    return os.path.join(episode_root, "cost-ledger.json")


def record(episode_root, stage, items, unit="积分"):
    """把实际消耗写进台账，供最终核算与复盘。"""
    p = ledger_path(episode_root)
    data = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"entries": []}
    total = sum(float(i.get("cost", 0)) for i in items)
    data["entries"].append({
        "stage": stage,
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "items": items,
        "total": round(total, 1),
        "unit": unit,
    })
    data["grand_total"] = round(sum(e["total"] for e in data["entries"]), 1)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data["grand_total"]
