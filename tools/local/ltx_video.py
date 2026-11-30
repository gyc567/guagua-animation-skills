"""本地 LTX-2.3 系视频生成（ComfyUI + GGUF，0 积分）。

资产组合（都在本机）：
- 主模型：10Eros_v1-Q4_K_M.gguf（13.3GB，LTX-2.3 蒸馏版 GGUF）
- 文本编码器：gemma_3_12B_it_fp4_mixed.safetensors（8.8GB）
- VAE：taeltx2_3.safetensors

用我们这版 ComfyUI(0.46.3) 自带的节点拼精简图（视频单轨，不做音频分支）：
UnetLoaderGGUF → CLIPLoader(ltxv) → LTXVConditioning → LTXVImgToVideoInplace
→ CFGGuider + KSamplerSelect + KSampler → VAEDecodeTiled → CreateVideo → SaveVideo
"""
import json
import os
import shutil
import subprocess
import time

HOST = os.environ.get("COMFY_HOST", "http://127.0.0.1:8188")
INPUT_DIR = os.environ.get("COMFY_INPUT", os.path.expanduser("~/ComfyUI-Shared/input"))
OUTPUT_DIR = os.environ.get("COMFY_OUTPUT", os.path.expanduser("~/ComfyUI-Shared/output"))

UNET = os.environ.get("LTX_UNET", "10Eros_v1-Q4_K_M.gguf")
GEMMA = os.environ.get("LTX_GEMMA", "gemma-3-12b-it-ablit-norms-biproj-fp8mixed.safetensors")
VAE = os.environ.get("LTX_VAE", "LTX23_video_vae_bf16.safetensors")
PROJECTION = os.environ.get("LTX_PROJECTION", "ltx-2.3_text_projection_bf16.safetensors")

NEGATIVE = ("blurry, low quality, still frame, watermark, overlay, titles, subtitles, "
            "has blurbox, deformed, extra limbs, mutated hands, text")


def _post(path, payload):
    req = subprocess.run(["curl", "-s", "-X", "POST", "-H", "Content-Type: application/json",
                          "-d", json.dumps(payload), HOST + path], capture_output=True, text=True)
    return req.stdout


def _get(path):
    return subprocess.run(["curl", "-s", HOST + path], capture_output=True, text=True).stdout


def build_graph(prompt, first_frame, width=768, height=512, length=49, steps=20, cfg=3.0,
                fps=24, seed=1, lora_name=None, lora_strength=0.8):
    os.makedirs(INPUT_DIR, exist_ok=True)
    name = os.path.basename(first_frame)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", first_frame,
                    "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}",
                    os.path.join(INPUT_DIR, name)], check=True)

    g = {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": UNET}},
        "2": {"class_type": "LTXAVTextEncoderLoader",
              "inputs": {"text_encoder": GEMMA, "ckpt_name": PROJECTION, "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": VAE}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": NEGATIVE}},
        "6": {"class_type": "LTXVConditioning", "inputs": {"positive": ["4", 0], "negative": ["5", 0],
                                                          "frame_rate": fps}},
        "7": {"class_type": "LoadImage", "inputs": {"image": name}},
        "8": {"class_type": "LTXVPreprocess", "inputs": {"image": ["7", 0], "img_compression": 18}},
        "9": {"class_type": "EmptyLTXVLatentVideo", "inputs": {"width": width, "height": height,
                                                               "length": length, "batch_size": 1}},
        "10": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["3", 0], "image": ["8", 0],
                                                                "latent": ["9", 0], "strength": 1.0,
                                                                "bypass": False}},
        "11": {"class_type": "LTXVScheduler",
               "inputs": {"steps": steps, "max_shift": 2.05, "base_shift": 0.95, "stretch": True,
                          "terminal": 0.1, "latent": ["10", 0]}},
        "12": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "13": {"class_type": "CFGGuider", "inputs": {"model": ["1", 0], "positive": ["4", 0],
                                                     "negative": ["5", 0], "cfg": cfg}},
        "14": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "15": {"class_type": "SamplerCustomAdvanced",
               "inputs": {"noise": ["12", 0], "guider": ["13", 0], "sampler": ["14", 0],
                          "sigmas": ["11", 0], "latent_image": ["10", 0]}},
        "16": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["15", 0], "vae": ["3", 0],
                                                          "tile_size": 768, "overlap": 64,
                                                          "temporal_size": 64, "temporal_overlap": 8}},
        # 这版 ComfyUI 的 CreateVideo/SaveVideo 类型校验有问题，直接存帧，视频用本地 ffmpeg 合
        "17": {"class_type": "SaveImage", "inputs": {"images": ["16", 0], "filename_prefix": "xyq_ltx_frames"}},
    }
    if lora_name:
        g["18"] = {"class_type": "LoraLoaderModelOnly",
                   "inputs": {"model": ["1", 0], "lora_name": lora_name, "strength_model": lora_strength}}
        g["13"]["inputs"]["model"] = ["18", 0]
    return g


def generate(prompt, first_frame, dest, timeout=7200, **kw):
    g = build_graph(prompt, first_frame, **kw)
    res = json.loads(_post("/prompt", {"prompt": g}) or "{}")
    if "prompt_id" not in res:
        raise RuntimeError(f"ComfyUI 拒绝任务: {json.dumps(res, ensure_ascii=False)[:600]}")
    pid = res["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < timeout:
        hist = json.loads(_get(f"/history/{pid}") or "{}")
        if pid in hist:
            outs = hist[pid].get("outputs", {})
            files = [f for o in outs.values() for f in o.get("images", [])]
            vids = [f for o in outs.values() for f in o.get("videos", [])]
            if vids:
                f = vids[0]
                src = os.path.join(OUTPUT_DIR, f.get("subfolder", ""), f["filename"])
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copy(src, dest)
                return dest
            if files:
                # 帧序列 → 本地 ffmpeg 合成（SaveImage 的输出是文件根目录的 xyq_ltx_frames_*.png）
                import tempfile
                import shutil as _sh
                allf = sorted(f for f in os.listdir(OUTPUT_DIR) if f.startswith("xyq_ltx_frames_") and f.endswith(".png"))
                want = int(kw.get("length", 49))
                use = allf[-want:] if len(allf) >= want else allf
                if not use:
                    break
                with tempfile.TemporaryDirectory() as td:
                    for i, fn in enumerate(use, 1):
                        _sh.copy(os.path.join(OUTPUT_DIR, fn), os.path.join(td, f"{i:05d}.png"))
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(kw.get("fps", 24)),
                           "-i", os.path.join(td, "%05d.png"),
                           "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", dest]
                    subprocess.run(cmd, check=True)
                return dest
            status = hist[pid].get("status", {})
            if status.get("status_str") == "error":
                raise RuntimeError(f"ComfyUI 报错: {str(status)[:500]}")
        time.sleep(5)
    # 兜底：找输出目录里最新的 mp4
    d = os.path.join(OUTPUT_DIR, "xyq_local_ltx")
    if os.path.isdir(d):
        cands = sorted([os.path.join(d, f) for f in os.listdir(d) if f.endswith(".mp4")],
                       key=os.path.getmtime)
        if cands:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(cands[-1], dest)
            return dest
    raise TimeoutError(f"超时 {timeout}s")
