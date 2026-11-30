"""小云雀 CLI 客户端封装。

统一处理：可执行文件定位、JSON 解析（单行/多行两种返回）、余额与模型查询、
图像与视频生成提交、任务轮询、产物定位。

要点（来自实战教训）：
- 模型 key 必须来自 model list 的完整值，不自行拼接
- 下载失败要用同一 thread_id/run_id 重新查询，不要重新提交（会重复扣费）
"""
import json
import os
import subprocess
import time

_NPM_ROOT = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
CLI = os.path.join(_NPM_ROOT, "@pippit-dev/cli/bin/pippit-tool-cli")


def run(args, check=True):
    p = subprocess.run([CLI] + args, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"小云雀 CLI 调用失败:\n{(p.stderr or p.stdout)[-1500:]}")
    return p.stdout if p.returncode == 0 else None


def parse_json(text):
    raw = (text or "").strip()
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


def balance():
    """当前积分余额；查不到返回 None。"""
    try:
        d = parse_json(run(["get-credit-balance"], check=False) or "")
        v = d.get("total_remain_amount")
        return float(v) if v is not None else None
    except Exception:
        return None


def models(kind="video", refresh=False):
    args = ["model", "list", "--type", kind]
    if refresh:
        args.append("--refresh")
    d = parse_json(run(args, check=False) or "")
    return d.get("models", [])


def generate_image(prompt, model="智能图片V2.5 Pro", refs=None, ratio="3",
                   resolution="1K", effort="medium", count=1):
    args = ["generate-image", "--model", model, "--effort", effort,
            "--resolution", resolution, "--ratio", ratio,
            "--generate-image-count", str(count), "--prompt", prompt]
    for r in refs or []:
        args += ["--image", r]
    d = parse_json(run(args, check=False) or "")
    if "thread_id" not in d:
        raise RuntimeError(f"图像生成提交失败: {str(d)[:400]}")
    return d


def generate_video(prompt, model, image=None, duration=4, ratio="9:16", resolution=None):
    args = ["generate-video", "--model", model, "--task-type", "reference", "--prompt", prompt]
    for i in image or []:
        args += ["--image", i]
    args += ["--duration", str(duration), "--ratio", ratio]
    if resolution:
        args += ["--resolution", resolution]
    d = parse_json(run(args, check=False) or "")
    if "thread_id" not in d:
        raise RuntimeError(f"视频生成提交失败: {str(d)[:400]}")
    return d


def query(thread_id, run_id, download_dir):
    p = subprocess.run([CLI, "query-result", "--thread-id", thread_id,
                        "--run-id", run_id, "--download-dir", download_dir],
                       capture_output=True, text=True)
    if p.returncode != 0:
        return {"status": "cli_error", "error": (p.stderr or p.stdout)[:600]}
    return parse_json(p.stdout)


def wait(thread_id, run_id, download_dir, max_wait=90, interval=10):
    """轮询到终态。终态里 completed=True 且有产物才算成功。"""
    os.makedirs(download_dir, exist_ok=True)
    for _ in range(max_wait):
        d = query(thread_id, run_id, download_dir)
        st = d.get("status")
        if st in ("succeeded", "completed", "failed", "canceled", "interrupted", "input_required"):
            return d
        time.sleep(interval)
    return {"status": "timeout"}


def find_output(result):
    """从查询结果里取本地产物路径。"""
    for key in ("videos", "images", "outputs"):
        for item in result.get(key) or []:
            if isinstance(item, dict):
                p = item.get("output_path") or item.get("path") or item.get("local_path")
                if p and os.path.exists(p):
                    return p
    return None

def resolve_video_key(name, refresh=False):
    """按模型名解析真实 key。

    配置文件里存的是模型名而不是 key：key 会随服务端变化，且部分环境会对 key 做占位符替换，
    写在文件里的占位符在运行时不会被展开，必须每次按名��查一次。
    """
    if not name:
        raise RuntimeError("未指定视频模型名")
    for m in models("video", refresh=refresh):
        if m.get("name") == name:
            return m["key"]
    for m in models("video", refresh=refresh):
        if name.lower() in str(m.get("name", "")).lower():
            return m["key"]
    raise RuntimeError(f"模型列表里没有 {name}")
