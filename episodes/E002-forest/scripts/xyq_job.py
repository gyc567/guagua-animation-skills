#!/usr/bin/env python3
"""小云雀 CLI 任务提交 + 轮询 + 下载。

用法:
  python3 xyq_job.py submit-image --prompt "..." [--ref a.jpg --ref b.jpg] [--ratio 3] [--resolution 1K] [--effort medium]
  python3 xyq_job.py submit-video --prompt "..." --model Seedance_2.5 [--image keyframes/S001.png] [--duration 4] [--ratio 9:16] [--resolution 720p]
  python3 xyq_job.py wait --thread-id X --run-id Y --dir ./xyq_output
"""
import argparse
import json
import os
import subprocess
import sys
import time

_NPM_ROOT = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
CLI = os.path.join(_NPM_ROOT, "@pippit-dev/cli/bin/pippit-tool-cli")

EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(args):
    p = subprocess.run([CLI] + args, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(f"[cli-error] {p.stderr or p.stdout}\n")
        sys.exit(1)
    return p.stdout


def parse_json_line(text):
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
    raise SystemExit(f"无法解析 CLI 输出: {text[:500]}")


def abspath(p):
    return p if os.path.isabs(p) else os.path.join(EP, p)


def submit_image(a):
    args = ["generate-image", "--model", a.model, "--prompt", a.prompt,
            "--generate-image-count", str(a.count)]
    for r in (a.ref or []):
        args += ["--image", abspath(r)]
    if a.ratio:
        args += ["--ratio", a.ratio]
    if a.resolution:
        args += ["--resolution", a.resolution]
    if a.effort:
        args += ["--effort", a.effort]
    out = parse_json_line(run(args))
    print(json.dumps({"thread_id": out["thread_id"], "run_id": out["run_id"],
                      "web_thread_link": out.get("web_thread_link")}, ensure_ascii=False))


def submit_video(a):
    args = ["generate-video", "--model", a.model, "--prompt", a.prompt,
            "--task-type", "reference"]
    for i in (a.image or []):
        args += ["--image", abspath(i)]
    args += ["--duration", str(a.duration), "--ratio", a.ratio, "--resolution", a.resolution]
    out = parse_json_line(run(args))
    print(json.dumps({"thread_id": out["thread_id"], "run_id": out["run_id"],
                      "web_thread_link": out.get("web_thread_link")}, ensure_ascii=False))


def query(thread_id, run_id, dl_dir):
    p = subprocess.run([CLI, "query-result", "--thread-id", thread_id,
                        "--run-id", run_id, "--download-dir", dl_dir],
                       capture_output=True, text=True)
    if p.returncode != 0:
        return {"status": "cli_error", "error": (p.stderr or p.stdout)[:800]}
    try:
        return parse_json_line(p.stdout)
    except SystemExit:
        return {"status": "unparsed", "raw": p.stdout[:800]}


def wait(a):
    dl = abspath(a.dir)
    os.makedirs(dl, exist_ok=True)
    for _ in range(a.max_wait):
        r = query(a.thread_id, a.run_id, dl)
        st = r.get("status")
        if st in ("succeeded", "completed", "failed", "canceled", "interrupted", "input_required"):
            print(json.dumps(r, ensure_ascii=False)[:6000])
            return 0 if st in ("succeeded", "completed") else 1
        time.sleep(10)
    print(json.dumps({"status": "timeout"}, ensure_ascii=False))
    return 2


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    si = sub.add_parser("submit-image")
    si.add_argument("--prompt", required=True)
    si.add_argument("--model", default="智能图片V2.5 Pro")
    si.add_argument("--ref", action="append")
    si.add_argument("--ratio")
    si.add_argument("--resolution")
    si.add_argument("--effort")
    si.add_argument("--count", type=int, default=1)
    si.set_defaults(func=submit_image)

    sv = sub.add_parser("submit-video")
    sv.add_argument("--prompt", required=True)
    sv.add_argument("--model", default="Seedance_2.5")
    sv.add_argument("--image", action="append")
    sv.add_argument("--duration", type=int, default=4)
    sv.add_argument("--ratio", default="9:16")
    sv.add_argument("--resolution", default="720p")
    sv.set_defaults(func=submit_video)

    sw = sub.add_parser("wait")
    sw.add_argument("--thread-id", required=True)
    sw.add_argument("--run-id", required=True)
    sw.add_argument("--dir", required=True)
    sw.add_argument("--max-wait", type=int, default=90)
    sw.set_defaults(func=wait)

    a = ap.parse_args()
    sys.exit(a.func(a) or 0)


if __name__ == "__main__":
    main()
