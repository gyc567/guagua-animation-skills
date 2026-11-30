#!/usr/bin/env python3
"""grok 无头模式封装（云端文本后端）。

用于**文本阶段**：故事、节拍表、分镜内容、提示词措辞、验收清单。
媒体阶段（图像/视频）默认仍走小云雀；本地模型只在显式 `--provider local` 时启用。

grok 支持 `--output-format json` 与 `--json-schema`，正好对应本项目的"结构化数据"要求：
创意由模型产出，结构由 schema 保证，落盘后仍走同一套校验与流水线。

登录：grok login --device-code（或设置 XAI_API_KEY）

用法：
  from grok_text import generate
  data = generate("写一个 70 秒无对白动画的故事", schema={...})
"""
import json
import os
import subprocess

GROK = os.environ.get("GROK_BIN", os.path.expanduser("~/.local/bin/grok"))


def generate(prompt, schema=None, cwd=None, timeout=600, extra_args=None):
    """无头跑一次 grok，返回解析后的 JSON（无 schema 时返回字符串）。"""
    args = [GROK, "--output-format", "json"]
    if schema:
        args += ["--json-schema", json.dumps(schema, ensure_ascii=False)]
    if cwd:
        args += ["--cwd", cwd]
    if extra_args:
        args += extra_args
    args.append(prompt)
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    out = (p.stdout or "").strip()
    if p.returncode != 0:
        raise RuntimeError(f"grok 失败({p.returncode}): {(p.stderr or out)[-600:]}")
    # output-format json 时输出是一个 JSON 字符串或对象
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        return out
    if isinstance(data, dict):
        # 可能是 {"type":"result","result":{...}} 这类包装
        for key in ("result", "structured_output", "output", "text"):
            if key in data:
                inner = data[key]
                if isinstance(inner, str):
                    try:
                        return json.loads(inner)
                    except json.JSONDecodeError:
                        return inner
                return inner
    return data


def available():
    """检查 grok 是否可用（已登录）。"""
    try:
        p = subprocess.run([GROK, "--version"], capture_output=True, text=True, timeout=30)
        return p.returncode == 0
    except Exception:
        return False
