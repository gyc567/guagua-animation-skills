#!/usr/bin/env python3
"""从 Mixkit 抓取免费音效（Mixkit Sound Effects Free License，可商用、无需署名）。

用途：为动画集准备真实音效素材，替代粗略的振荡器合成。
只抓取页面上的 preview 音频（免费许可范围内的试听文件）。

用法:
  python3 tools/fetch_sfx.py --out episodes/E002-forest/audio/sfx_mixkit \
      --categories forest,animals,birds,water,wind,insects,footsteps,impact \
      --keywords splash,howl,bee,wing,step,branch,crash,wind,bird
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request

PREVIEW_RE = re.compile(r"data-audio-player-preview-url-value=\"(https://assets\.mixkit\.co/[^\"]+\.mp3)\"")
ITEM_ID_RE = re.compile(r"data-audio-player-item-id-value=\"(\d+)\"")
TITLE_RE = re.compile(r"item-grid-card__title\">\s*(.+?)\s*</h2>", re.S)


def slugify(name, item_id):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return f"{s}-{item_id}" if s else f"sfx-{item_id}"


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="ignore")


def parse_items(html):
    """把页面切成 item 块，每块解析 id / preview / 标题。"""
    items = []
    blocks = html.split('class="item-grid__item"')
    for b in blocks[1:]:
        m_url = PREVIEW_RE.search(b)
        m_id = ITEM_ID_RE.search(b)
        if not (m_url and m_id):
            continue
        m_title = TITLE_RE.search(b)
        name = re.sub(r"\s+", " ", m_title.group(1)).strip() if m_title else f"sfx {m_id.group(1)}"
        items.append({
            "id": m_id.group(1),
            "slug": slugify(name, m_id.group(1)),
            "name": name,
            "url": m_url.group(1),
        })
    # 同一条目可能在页面里重复出现，按 id 去重
    seen, uniq = set(), []
    for it in items:
        if it["id"] in seen:
            continue
        seen.add(it["id"])
        uniq.append(it)
    return uniq


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if len(data) < 2000:
        raise ValueError(f"文件过小，可能失败: {len(data)} bytes")
    with open(dest, "wb") as f:
        f.write(data)
    return len(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--categories", default="forest,animals,birds,water,wind,insects,footsteps,impact,ambience")
    ap.add_argument("--keywords", default="")
    ap.add_argument("--max-per-category", type=int, default=12)
    ap.add_argument("--select", help="精选清单文件，每行 '分类<TAB>音效标题'")
    ap.add_argument("--list-only", action="store_true")
    a = ap.parse_args()

    cats = [c.strip() for c in a.categories.split(",") if c.strip()]
    kws = [k.strip().lower() for k in a.keywords.split(",") if k.strip()]
    os.makedirs(a.out, exist_ok=True)

    wanted = {}
    if a.select:
        with open(a.select, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = [p.strip() for p in line.split("\t")]
                if len(parts) >= 2:
                    wanted.setdefault(parts[0], []).append(parts[1])
        cats = list(wanted.keys())   # 精选模式只抓清单里的分类，不混入默认分类

    catalog = []
    for c in cats:
        url = f"https://mixkit.co/free-sound-effects/{c}/"
        try:
            html = fetch(url)
        except Exception as e:
            print(f"[warn] 抓取失败 {c}: {e}", file=sys.stderr)
            continue
        items = parse_items(html)
        if c in wanted:
            titles = [t.lower() for t in wanted[c]]
            items = [i for i in items if i["name"].lower() in titles]
            missing = [t for t in wanted[c] if t.lower() not in {i["name"].lower() for i in items}]
            for m in missing:
                print(f"[warn] {c} 未找到: {m}", file=sys.stderr)
        elif kws:
            items = [i for i in items if any(k in i["name"].lower() or k in i["slug"].lower() for k in kws)]
            items = items[: a.max_per_category]
        for it in items:
            it["category"] = c
            it["page"] = url
            catalog.append(it)

    with open(os.path.join(a.out, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    if a.list_only:
        for it in catalog:
            print(f"{it['category']:<10} {it['name']}")
        return

    saved = []
    for it in catalog:
        dest = os.path.join(a.out, f"{it['slug']}.mp3")
        if os.path.exists(dest) and os.path.getsize(dest) > 2000:
            saved.append(it["slug"])
            continue
        try:
            size = download(it["url"], dest)
            saved.append(it["slug"])
            print(f"[ok] {it['slug']} ({size//1024}KB)", file=sys.stderr)
        except Exception as e:
            print(f"[warn] 下载失败 {it['slug']}: {e}", file=sys.stderr)

    with open(os.path.join(a.out, "SOURCES.md"), "w", encoding="utf-8") as f:
        f.write("# 音效来源\n\n")
        f.write("全部来自 [Mixkit](https://mixkit.co/free-sound-effects/) 的免费音效，"
                "适用 [Mixkit Sound Effects Free License](https://mixkit.co/license/#sfxFreeLicense)："
                "可商用、可修改、无需署名。本目录只包含页面提供的试听文件。\n\n")
        f.write("| 文件 | 名称 | 分类 | 来源页 |\n|---|---|---|---|\n")
        for it in catalog:
            f.write(f"| `{it['slug']}.mp3` | {it['name']} | {it['category']} | {it['page']} |\n")

    print(f"[done] 共 {len(saved)} 条音效 -> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
