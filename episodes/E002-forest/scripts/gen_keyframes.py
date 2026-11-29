#!/usr/bin/env python3
"""批量生成 E002 关键帧：小云雀 CLI 提交 → 轮询 → 下载 → 归档 → 写 manifest。

用法:
  python3 gen_keyframes.py                # 生成全部缺失的镜头
  python3 gen_keyframes.py S001 S012     # 只生成指定镜头
断点续跑：已存在的 keyframes/S0xx.png 会跳过，manifest 记录每个镜头的 thread/run id。
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prompts import PROMPTS, REFS, STYLE  # noqa: E402

EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(
    subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip(),
    "@pippit-dev/cli/bin/pippit-tool-cli")

KF_DIR = os.path.join(EP, "keyframes")
OUT_DIR = os.path.join(EP, "xyq_output", "keyframes")
MANIFEST = os.path.join(EP, "keyframes-manifest.json")
MODEL = os.environ.get("XYQ_IMAGE_MODEL", "智能图片V2.5 Pro")
RESOLUTION = os.environ.get("XYQ_RESOLUTION", "1K")
EFFORT = os.environ.get("XYQ_EFFORT", "medium")


def load_manifest():
    if os.path.exists(MANIFEST):
        with open(MANIFEST) as f:
            return json.load(f)
    return {}


def save_manifest(m):
    with open(MANIFEST, "w") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)


def cli(args):
    p = subprocess.run([CLI] + args, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def parse_json(text):
    raw = text.strip()
    start = raw.find("{")
    if start >= 0:
        try:
            return json.loads(raw[start:])
        except json.JSONDecodeError:
            pass
    for line in reversed(raw.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    return {}


def submit(shot, refs, body):
    args = ["generate-image", "--model", MODEL, "--effort", EFFORT,
            "--resolution", RESOLUTION, "--ratio", "3", "--generate-image-count", "1",
            "--prompt", STYLE + " " + body]
    for r in refs:
        args += ["--image", os.path.join(EP, REFS[r])]
    rc, out, err = cli(args)
    if rc != 0:
        return None, err or out
    d = parse_json(out)
    if "thread_id" not in d:
        return None, out[:400]
    return d, None


def poll(thread_id, run_id, max_wait=60):
    dl = os.path.join(OUT_DIR, thread_id)
    os.makedirs(dl, exist_ok=True)
    for _ in range(max_wait):
        rc, out, err = cli(["query-result", "--thread-id", thread_id,
                            "--run-id", run_id, "--download-dir", dl])
        if rc != 0:
            time.sleep(8)
            continue
        d = parse_json(out)
        st = d.get("status")
        if st in ("succeeded", "completed"):
            return d
        if st in ("failed", "canceled", "interrupted", "input_required"):
            return d
        time.sleep(8)
    return {"status": "timeout"}


def find_output(d):
    for key in ("images", "videos", "outputs"):
        for item in d.get(key) or []:
            if isinstance(item, dict):
                p = item.get("output_path") or item.get("path") or item.get("local_path")
                if p and os.path.exists(p):
                    return p
    return None


def main():
    shots = sys.argv[1:] or sorted(PROMPTS.keys())
    os.makedirs(KF_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = load_manifest()
    for shot in shots:
        dest = os.path.join(KF_DIR, f"{shot}.png")
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            print(f"[skip] {shot} 已存在", flush=True)
            continue
        refs, body = PROMPTS[shot]
        print(f"[submit] {shot} refs={refs}", flush=True)
        d, err = submit(shot, refs, body)
        if not d:
            print(f"[FAIL-SUBMIT] {shot}: {err}", flush=True)
            manifest.setdefault(shot, {})["error"] = str(err)[:400]
            save_manifest(manifest)
            continue
        manifest.setdefault(shot, {}).update(
            {"thread_id": d["thread_id"], "run_id": d["run_id"],
             "web_thread_link": d.get("web_thread_link"), "refs": refs,
             "model": MODEL, "resolution": RESOLUTION, "effort": EFFORT,
             "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
        save_manifest(manifest)
        res = poll(d["thread_id"], d["run_id"])
        out_path = find_output(res)
        if out_path:
            import shutil
            shutil.copy(out_path, dest)
            manifest[shot]["image_path"] = f"keyframes/{shot}.png"
            manifest[shot]["status"] = "generated"
            print(f"[ok] {shot} -> {dest}", flush=True)
        else:
            manifest[shot]["status"] = res.get("status", "unknown")
            manifest[shot]["error"] = json.dumps(res, ensure_ascii=False)[:500]
            print(f"[FAIL] {shot} status={res.get('status')}", flush=True)
        save_manifest(manifest)
    print("[done] 全部镜头处理完毕", flush=True)


if __name__ == "__main__":
    main()
