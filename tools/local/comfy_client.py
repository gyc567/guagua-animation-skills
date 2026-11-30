"""本地 ComfyUI 客户端（图像 / 图生图）。

模型：Z-Image Turbo（UNETLoader z_image_turbo_bf16 + CLIPLoader qwen_3_4b/lumina2 + VAE ae）
官方配方：ModelSamplingAuraFlow(shift=3) + KSampler(steps=8, cfg=1, res_multistep, simple)

两种模式：
- generate_image：纯文生图
- generate_img2img：以参考图起步（denoise<1），用于提升角色一致性
"""
import json
import os
import shutil
import time
import urllib.request

import numpy as np

HOST = os.environ.get("COMFY_HOST", "http://127.0.0.1:8188")
UNET = "z_image_turbo_bf16.safetensors"
CLIP = "qwen_3_4b.safetensors"
VAE = "ae.safetensors"
INPUT_DIR = os.environ.get("COMFY_INPUT", os.path.expanduser("~/ComfyUI-Shared/input"))
OUTPUT_DIR = os.environ.get("COMFY_OUTPUT", os.path.expanduser("~/ComfyUI-Shared/output"))


def _post(path, payload):
    req = urllib.request.Request(HOST + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")
        try:
            detail = json.loads(body)
            msg = detail.get("error", {}).get("message", body)
            node_err = detail.get("node_errors", {})
            if node_err:
                msg += " | 节点错误: " + json.dumps(node_err, ensure_ascii=False)[:600]
        except Exception:
            msg = body[:600]
        raise RuntimeError(f"ComfyUI 拒绝任务: {msg}") from None


def _get(path):
    with urllib.request.urlopen(HOST + path, timeout=60) as r:
        return json.loads(r.read().decode())


def snap(v, mult=16):
    """把尺寸对齐到 16 的倍数：MPS 上非整除尺寸会在 VAEDecode 报
    'MPSGaph does not support tensor dims larger than INT_MAX'（实为形状不合法）。"""
    return max(mult, int(round(v / mult)) * mult)


def portrait(w, h):
    """按 9:16 生成一组可用的尺寸（两边都对齐到 16）。"""
    h = snap(h)
    w = snap(w * h / 16 * 16 / h) if False else snap(w)
    return w, h


def _base_graph(prompt, seed, width, height, steps=8, cfg=1.0):
    """Z-Image Turbo 官方配方的 API 图。"""
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "lumina2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": VAE}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "5": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["4", 0]}},
        "6": {"class_type": "EmptySD3LatentImage",
              "inputs": {"width": width, "height": height, "batch_size": 1}},
        "7": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
        "8": {"class_type": "KSampler",
              "inputs": {"model": ["7", 0], "positive": ["4", 0], "negative": ["5", 0],
                         "latent_image": ["6", 0], "seed": seed, "steps": steps,
                         "cfg": cfg, "sampler_name": "res_multistep", "scheduler": "simple",
                         "denoise": 1.0}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": "xyq_local"}},
    }


def _run(graph, timeout=1800):
    res = _post("/prompt", {"prompt": graph})
    pid = res["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < timeout:
        hist = _get(f"/history/{pid}")
        if pid in hist:
            out = hist[pid].get("outputs", {})
            files = []
            for node_out in out.values():
                for img in node_out.get("images", []):
                    files.append(img)
            if files:
                return files, res
            status = hist[pid].get("status", {})
            if status.get("status_str") in ("error",):
                raise RuntimeError(f"ComfyUI 报错: {str(status)[:500]}")
        time.sleep(3)
    raise TimeoutError(f"ComfyUI 任务超时 {timeout}s")


def _save(files, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    f = files[0]
    src = os.path.join(OUTPUT_DIR, f.get("subfolder", ""), f["filename"])
    shutil.copy(src, dest)
    return dest


def generate_image(prompt, dest, width=1024, height=1024, seed=None, steps=8, cfg=1.0):
    """文生图。"""
    graph = _base_graph(prompt, seed if seed is not None else int(time.time()), width, height, steps, cfg)
    files, _ = _run(graph)
    return _save(files, dest)


def generate_img2img(prompt, ref_image, dest, denoise=0.55, width=1024, height=1024,
                     seed=None, steps=8, cfg=1.0):
    """以参考图起步（denoise 越低越像原图）。"""
    os.makedirs(INPUT_DIR, exist_ok=True)
    # 参考图必须先对齐到目标尺寸：VAEEncode 出的 latent 尺寸跟图走，
    # 与采样用的 latent 尺寸不一致会在 MPS 上报形状错误
    name = os.path.basename(ref_image)
    src = os.path.join(INPUT_DIR, name)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref_image,
                    "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                           f"crop={width}:{height}", src], check=True)
    graph = _base_graph(prompt, seed if seed is not None else int(time.time()), width, height, steps, cfg)
    graph["11"] = {"class_type": "LoadImage", "inputs": {"image": name}}
    graph["12"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["11", 0], "vae": ["3", 0]}}
    graph["6"] = {"class_type": "EmptySD3LatentImage",
                  "inputs": {"width": width, "height": height, "batch_size": 1}}
    graph["8"]["inputs"]["latent_image"] = ["12", 0]
    graph["8"]["inputs"]["denoise"] = denoise
    files, _ = _run(graph)
    return _save(files, dest)


def health():
    try:
        s = _get("/system_stats")
        return {"ok": True, "version": s["system"].get("comfyui_version"),
                "ram_free_gb": round(s["system"].get("ram_free", 0) / 1e9, 1)}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def read_image(path):
    """读图尺寸，用于校验。"""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    try:
        w, h = out.split(",")
        return int(w), int(h)
    except Exception:
        return None


import subprocess  # noqa: E402  (放在末尾避免顶部循环引用)


# ---------- 本地视频生成（Wan 2.2 I2V + lightx2v 4 步加速） ----------

WAN_LOW = "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors"
WAN_HIGH = "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors"
WAN_LORA_LOW = "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors"
WAN_LORA_HIGH = "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors"
WAN_VAE = "wan_2.1_vae.safetensors"
WAN_CLIP = "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
# MPS 不支持 fp8 权重运算：fp8_e4m3fn_fast 会在加载时转成 fp16 计算（MPS 兼容但更慢更吃内存）
WEIGHT_DTYPE = os.environ.get("COMFY_WEIGHT_DTYPE", "fp8_e4m3fn_fast")

NEGATIVE = ("色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，"
            "最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，"
            "画得不好的脸部，畸形的，比例失调，多余肢体，静止画面，水印，文字")


def generate_video_i2v(prompt, first_frame, dest, width=480, height=832, length=49,
                       steps=4, shift=5.0, fps=16, cfg=1.0, seed=None, timeout=3600,
                       save_frames_prefix=None):
    """图生视频：Wan 2.2 I2V + lightx2v 4 步 LoRA。

    两段采样（低噪 0→2 / 高噪 2→4）对应 Wan 2.2 的双模型结构。
    """
    os.makedirs(INPUT_DIR, exist_ok=True)
    name = os.path.basename(first_frame)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", first_frame,
                    "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                           f"crop={width}:{height}", os.path.join(INPUT_DIR, name)], check=True)
    seed = seed if seed is not None else int(time.time()) % 100000

    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": WAN_LOW, "weight_dtype": WEIGHT_DTYPE}},
        "2": {"class_type": "UNETLoader", "inputs": {"unet_name": WAN_HIGH, "weight_dtype": WEIGHT_DTYPE}},
        "3": {"class_type": "LoraLoaderModelOnly",
              "inputs": {"model": ["1", 0], "lora_name": WAN_LORA_LOW, "strength_model": 1.0}},
        "4": {"class_type": "LoraLoaderModelOnly",
              "inputs": {"model": ["2", 0], "lora_name": WAN_LORA_HIGH, "strength_model": 1.0}},
        "5": {"class_type": "CLIPLoader", "inputs": {"clip_name": WAN_CLIP, "type": "wan", "device": "default"}},
        "6": {"class_type": "VAELoader", "inputs": {"vae_name": WAN_VAE}},
        "7": {"class_type": "LoadImage", "inputs": {"image": name}},
        "8": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["5", 0], "text": prompt}},
        "9": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["5", 0], "text": NEGATIVE}},
        # WanImageToVideo 输出：[0]=正COND [1]=负COND [2]=LATENT
        "10": {"class_type": "WanImageToVideo",
               "inputs": {"positive": ["8", 0], "negative": ["9", 0], "vae": ["6", 0],
                          "width": width, "height": height, "length": length, "batch_size": 1,
                          "start_image": ["7", 0]}},
        "11": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["3", 0], "shift": shift}},
        "12": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["4", 0], "shift": shift}},
        # 第一段：高噪模型 0→2 步，加噪，保留剩余噪声
        "13": {"class_type": "KSamplerAdvanced",
               "inputs": {"model": ["12", 0], "add_noise": "enable", "noise_seed": seed,
                          "steps": steps, "cfg": cfg, "sampler_name": "euler", "scheduler": "simple",
                          "positive": ["10", 0], "negative": ["10", 1], "latent_image": ["10", 2],
                          "start_at_step": 0, "end_at_step": steps // 2,
                          "return_with_leftover_noise": "enable"}},
        # 第二段：低噪模型 2→4 步，不再加噪
        "14": {"class_type": "KSamplerAdvanced",
               "inputs": {"model": ["11", 0], "add_noise": "disable", "noise_seed": seed,
                          "steps": steps, "cfg": cfg, "sampler_name": "euler", "scheduler": "simple",
                          "positive": ["10", 0], "negative": ["10", 1], "latent_image": ["13", 0],
                          "start_at_step": steps // 2, "end_at_step": steps,
                          "return_with_leftover_noise": "disable"}},
        "15": {"class_type": "VAEDecode", "inputs": {"samples": ["14", 0], "vae": ["6", 0]}},
        "16": {"class_type": "CreateVideo",
               "inputs": {"images": ["15", 0], "fps": fps, "bit_depth": 8,
                          "color_space": "sRGB", "chroma_subsampling": "auto", "codec": "auto"}},
        "17": {"class_type": "SaveVideo", "inputs": {"video": ["16", 0], "filename_prefix": "xyq_local_i2v",
                                                     "format": "auto", "codec": "auto"}},
    }
    if save_frames_prefix:
        g["18"] = {"class_type": "SaveImage",
                   "inputs": {"images": ["15", 0], "filename_prefix": save_frames_prefix}}

    files, _ = _run(g, timeout=timeout)
    # SaveVideo 产物
    for f in files:
        if f.get("type") == "video" or str(f.get("filename", "")).endswith((".mp4", ".webm")):
            src = os.path.join(OUTPUT_DIR, f.get("subfolder", ""), f["filename"])
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(src, dest)
            return dest
    # 兜底：从 outputs 里找最近的 mp4
    outdir = os.path.join(OUTPUT_DIR, "xyq_local_i2v")
    cands = sorted([os.path.join(outdir, f) for f in os.listdir(outdir) if f.endswith(".mp4")],
                   key=os.path.getmtime)
    if cands:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy(cands[-1], dest)
        return dest
    raise RuntimeError(f"未找到视频产物: {files}")


# ---------- Wan 2.2 TI2V-5B（单模型，MPS 友好） ----------

WAN5B = "wan2.2_ti2v_5B_fp16.safetensors"
WAN5B_VAE = "wan2.2_vae.safetensors"


def generate_video_5b(prompt, first_frame, dest, width=640, height=1152, length=61,
                     steps=20, shift=8.0, fps=16, cfg=5.0, seed=None, timeout=5400,
                       save_frames_prefix=None):
    """Wan 2.2 TI2V-5B 图生视频：单模型 + Wan22ImageToVideoLatent + 单个 KSampler。

    与 14B 版相比：单模型、无需双段采样、权重是 fp16（MPS 原生支持）。
    """
    os.makedirs(INPUT_DIR, exist_ok=True)
    name = os.path.basename(first_frame)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", first_frame,
                    "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                           f"crop={width}:{height}", os.path.join(INPUT_DIR, name)], check=True)
    seed = seed if seed is not None else int(time.time()) % 100000

    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": WAN5B, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": WAN_CLIP, "type": "wan", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": WAN5B_VAE}},
        "4": {"class_type": "LoadImage", "inputs": {"image": name}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": NEGATIVE}},
        "7": {"class_type": "Wan22ImageToVideoLatent",
              "inputs": {"vae": ["3", 0], "width": width, "height": height,
                         "length": length, "batch_size": 1, "start_image": ["4", 0]}},
        "8": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["1", 0], "shift": shift}},
        "9": {"class_type": "KSampler",
              "inputs": {"model": ["8", 0], "seed": seed, "steps": steps, "cfg": cfg,
                         "sampler_name": "uni_pc", "scheduler": "simple",
                         "positive": ["5", 0], "negative": ["6", 0],
                         "latent_image": ["7", 0], "denoise": 1.0}},
        "10": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["3", 0]}},
        "11": {"class_type": "CreateVideo",
               "inputs": {"images": ["10", 0], "fps": fps, "bit_depth": 8,
                          "color_space": "sRGB", "chroma_subsampling": "auto", "codec": "auto"}},
        "12": {"class_type": "SaveVideo", "inputs": {"video": ["11", 0], "filename_prefix": "xyq_local_5b",
                                                      "format": "auto", "codec": "auto"}},
    }
    if save_frames_prefix:
        g["13"] = {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": save_frames_prefix}}

    files, _ = _run(g, timeout=timeout)
    for f in files:
        fn = f.get("filename", "")
        if str(fn).endswith((".mp4", ".webm")):
            src = os.path.join(OUTPUT_DIR, f.get("subfolder", ""), fn)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(src, dest)
            return dest
    outdir = os.path.join(OUTPUT_DIR, "xyq_local_5b")
    if os.path.isdir(outdir):
        cands = sorted([os.path.join(outdir, f) for f in os.listdir(outdir) if f.endswith(".mp4")],
                       key=os.path.getmtime)
        if cands:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(cands[-1], dest)
            return dest
    raise RuntimeError(f"未找到视频产物: {files}")


# ---------- LTX-2.3 / Sulphur 2（GGUF，ComfyUI-GGUF 插件） ----------

LTX_GGUF = "10Eros_v1-Q4_K_M"
LTX_TEXT_ENCODER = "gemma_3_12B_it_fp4_mixed.safetensors"
LTX_VAE = "taeltx2_3.safetensors"
LTX_NEGATIVE = ("low quality, worst quality, deformed, distorted, disfigured, motion smear, "
                "motion blur, overexposed, static, watermark, text, subtitle, jpeg artifacts, "
                "duplicate character, extra limbs, deformed hands, ugly")


def generate_video_ltx_gguf(prompt, first_frame, dest, width=768, height=1152, length=49,
                            steps=8, cfg=1.0, shift=2.05, fps=24, seed=None, timeout=5400,
                            strength=1.0, unet=LTX_GGUF, text_encoder=LTX_TEXT_ENCODER,
                            vae=LTX_VAE, ckpt_name=""):
    """LTX-2.3（Sulphur 2 系）图生视频，GGUF 权重。

    需要 ComfyUI-GGUF 插件（提供 UnetLoaderGGUF）。
    """
    os.makedirs(INPUT_DIR, exist_ok=True)
    # 文件名必须带尺寸：ComfyUI 的 LoadImage 会按路径缓存张量，
    # 同名文件改了尺寸仍会拿到旧图，导致 latent 尺寸对不上。
    stem = os.path.splitext(os.path.basename(first_frame))[0]
    name = f"{stem}_{width}x{height}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", first_frame,
                    "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                           f"crop={width}:{height}", os.path.join(INPUT_DIR, name)], check=True)
    seed = seed if seed is not None else int(time.time()) % 100000

    g = {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": unet if unet.endswith(".gguf") else unet + ".gguf"}},
        # 纯视频路径用普通 CLIPLoader(type=ltxv) 即可：
        # LTXAVTextEncoderLoader 是音频版专用，它要求同时再加载一个 checkpoint
        "2": {"class_type": "CLIPLoader",
              "inputs": {"clip_name": text_encoder, "type": "ltxv", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": vae}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": LTX_NEGATIVE}},
        "6": {"class_type": "LoadImage", "inputs": {"image": name}},
        # img_compression=0 → preprocess 原样返回。
        # 非 0 时 ComfyUI 的 preprocess 会把图像张量的第 0/1 维各砍一半（批次与高度），
        # 导致 VAE 出来的 latent 与目标 latent 尺寸对不上。
        "7": {"class_type": "LTXVPreprocess", "inputs": {"image": ["6", 0], "img_compression": 0}},
        # LTX-2.3 官方结构：空 latent → Inplace 灌入首帧 → 文本条件 → 调度
        "8": {"class_type": "EmptyLTXVLatentVideo",
              "inputs": {"width": width, "height": height, "length": length, "batch_size": 1}},
        "9": {"class_type": "LTXVImgToVideoInplace",
              "inputs": {"vae": ["3", 0], "image": ["7", 0], "latent": ["8", 0],
                         "strength": strength, "bypass": False}},
        "10": {"class_type": "LTXVConditioning",
               "inputs": {"positive": ["4", 0], "negative": ["5", 0], "frame_rate": fps}},
        "11": {"class_type": "LTXVScheduler",
               "inputs": {"steps": steps, "max_shift": shift, "base_shift": 0.95,
                          "stretch": True, "terminal": 0.1, "latent": ["9", 0]}},
        "12": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "13": {"class_type": "CFGGuider",
               "inputs": {"model": ["1", 0], "positive": ["10", 0], "negative": ["10", 1], "cfg": cfg}},
        "14": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "15": {"class_type": "SamplerCustomAdvanced",
               "inputs": {"noise": ["14", 0], "guider": ["13", 0], "sampler": ["12", 0],
                          "sigmas": ["11", 0], "latent_image": ["9", 0]}},
        "16": {"class_type": "VAEDecode", "inputs": {"samples": ["15", 0], "vae": ["3", 0]}},
        "17": {"class_type": "CreateVideo",
               "inputs": {"images": ["16", 0], "fps": fps, "bit_depth": 8,
                          "color_space": "sRGB", "chroma_subsampling": "auto", "codec": "auto"}},
        "18": {"class_type": "SaveVideo", "inputs": {"video": ["17", 0],
                                                     "filename_prefix": "xyq_local_ltx",
                                                     "format": "auto", "codec": "auto"}},
    }
    files, _ = _run(g, timeout=timeout)
    for f in files:
        fn = f.get("filename", "")
        if str(fn).endswith((".mp4", ".webm")):
            src = os.path.join(OUTPUT_DIR, f.get("subfolder", ""), fn)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(src, dest)
            return dest
    outdir = os.path.join(OUTPUT_DIR, "xyq_local_ltx")
    if os.path.isdir(outdir):
        cands = sorted([os.path.join(outdir, f) for f in os.listdir(outdir) if f.endswith(".mp4")],
                       key=os.path.getmtime)
        if cands:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy(cands[-1], dest)
            return dest
    raise RuntimeError(f"未找到视频产物: {files}")
