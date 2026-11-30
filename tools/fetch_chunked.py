#!/usr/bin/env python3
"""分块并行下载大文件（HF / hf-mirror）。

为什么不用 curl -C -：换源（直连↔镜像）后 etag 不一致，续传会反复失败；
分块 Range 请求没有这个依赖，且能并行提速。

用法:
  python3 tools/fetch_chunked.py <url> <dest> [--workers 8] [--mirror]
"""
import argparse
import os
import subprocess
import sys
import threading
import time


def head_size(url):
    """取文件总长：优先 Content-Range（镜像的 HEAD 常不给 content-length）。"""
    import re as _re
    for _ in range(8):
        p = subprocess.run(["curl", "-sIL", "--http1.1", "-r", "0-0", "--connect-timeout", "15",
                            "--max-time", "60", url], capture_output=True, text=True)
        out = p.stdout or ""
        m = _re.search(r"content-range:\s*bytes\s+0-0/(\d+)", out, _re.I)
        if m:
            return int(m.group(1))
        m = _re.search(r"x-linked-size:\s*(\d+)", out, _re.I)
        if m:
            return int(m.group(1))
        for line in out.splitlines():
            if line.lower().startswith("content-length:"):
                try:
                    v = int(line.split(":", 1)[1].strip())
                    if v > 1000:
                        return v
                except ValueError:
                    pass
        time.sleep(3)
    return 0


def worker(url, dest, start, end, idx, state):
    for attempt in range(12):
        if state["done"][idx]:
            return
        chunk = f"{dest}.part{idx}"
        have = os.path.getsize(chunk) if os.path.exists(chunk) else 0
        want = end - start + 1
        if have >= want:
            state["done"][idx] = True
            return
        p = subprocess.run(
            ["curl", "-sL", "--http1.1", "--connect-timeout", "15", "--max-time", "900",
             "-r", f"{start + have}-{end}", "-o", chunk, url],
            capture_output=True, text=True)
        size = os.path.getsize(chunk) if os.path.exists(chunk) else 0
        if size >= want:
            state["done"][idx] = True
            return
        time.sleep(3)
    state["done"][idx] = False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("dest")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--chunk-mb", type=int, default=16)
    a = ap.parse_args()

    dest = os.path.abspath(a.dest)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        print(f"[skip] 已存在 {dest}")
        return 0
    os.makedirs(os.path.dirname(dest), exist_ok=True)

    total = head_size(a.url)
    if not total:
        print("[fail] 无法获取文件大小")
        return 1
    print(f"[info] {os.path.basename(dest)}: {total/1073741824:.2f} GB，{a.workers} 线程分块")

    csize = a.chunk_mb * 1024 * 1024
    ranges = []
    s = 0
    while s < total:
        e = min(s + csize, total) - 1
        ranges.append((s, e))
        s = e + 1

    state = {"done": [False] * len(ranges)}
    threads = []
    for i, (st, en) in enumerate(ranges):
        t = threading.Thread(target=worker, args=(a.url, dest, st, en, i, state), daemon=True)
        t.start()
        threads.append(t)
        if len(threads) >= a.workers:
            threads.pop(0).join()

    for t in threads:
        t.join()
    if not all(state["done"]):
        print("[fail] 部分分块未完成")
        return 1

    with open(dest + ".tmp", "wb") as out:
        for i in range(len(ranges)):
            part = f"{dest}.part{i}"
            with open(part, "rb") as f:
                while True:
                    b = f.read(1 << 20)
                    if not b:
                        break
                    out.write(b)
            os.remove(part)
    os.replace(dest + ".tmp", dest)
    print(f"[done] {dest} ({os.path.getsize(dest)/1073741824:.2f} GB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
