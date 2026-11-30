# 本地后端实验记录（2026-11-30）

## 本地出图：✅ 可用
- 引擎：ComfyUI 0.46.3 + Z-Image Turbo（`z_image_turbo_bf16` + `qwen_3_4b` + `ae`）
- 实测：文生图 1024² 约 69 秒；img2img 576×1024 约 18 秒，**0 积分**
- 关键坑：
  1. MPS 上尺寸必须对齐 16 的倍数，且 **img2img 的参考图要先缩放到目标尺寸**，否则 VAEDecode 报
     `MPSGaph does not support tensor dims larger than INT_MAX`（实为形状不合法）
  2. img2img 起点必须用**同场景的已有关键帧**，用角色设定表会继承白底、丢掉整个场景
- 产物对比：本地版与云端版在角色、场景、构图上均可对齐，画质略软（576 放大到 1152）

## 本地生视频：✅ 已跑通（LTX-2.3 / 10Eros GGUF）
- 引擎：LTX-2.3（`10Eros_v1-Q4_K_M.gguf` 13.3GB）+ `LTX23_video_vae_bf16` + `gemma-3-12b-it-ablit-norms-biproj-fp8mixed` + `ltx-2.3_text_projection_bf16` + cond_safe 蒸馏 LoRA
- 实测：49 帧 / 20 步 / 768×512 约 6 分钟；512×896（9:16）约 6 分钟，**0 积分**
- 产物：`local-ltx-10eros-S020.mp4`（横屏样例）、`local-ltx-10eros-S014-9x16.mp4`（竖屏样例）
- 关键坑：
  1. 文本编码器必须是 **biproj 版 gemma**，配 `ltx-2.3_text_projection`（用 `LTXAVTextEncoderLoader`，需把投影层文件挂到 checkpoints/）
  2. VAE 必须用 `LTX23_video_vae_bf16`，用 0.02GB 的 `taeltx2_3` 会维度不匹配（12 vs 24）
  3. 这版 ComfyUI 的 `CreateVideo`/`SaveVideo` 类型校验有问题 → 改用 `SaveImage` 存帧 + 本地 ffmpeg 合成
  4. 尺寸必须是 16 的倍数
  5. 大文件下载：换源后 `curl -C -` 会因 etag 不一致反复失败 → 用 `tools/fetch_chunked.py` 分块并行（16MB/块，8 线程，1.35GB 约 70 秒）

## 本地生视频（Wan 路线）：❌ 画质崩坏（已弃用）
- 引擎：Wan 2.2 TI2V-5B fp16（`wan2.2_ti2v_5B_fp16` + `wan2.2_vae` + `umt5_xxl_fp8`）
- 10 步 / 320×576 / 33 帧：前两帧正常，第 3 帧起出现彩虹色错变（`local-wan5b-S020-10steps.mp4`）
- 20 步 / 480×832 / 49 帧：整段损坏，帧间差异均值 22（`local-wan5b-S020-20steps-corrupted.mp4`）
- 原因判断：官方只提供 fp16 权重（无 bf16），MPS 在 fp16 下高分辨率数值溢出；不是步数问题
- 14B 双模型路线也不通：fp8 权重 MPS 不支持（`Float8_e4m3fn` 无法转 MPS 后端），
  转 fp16 后双模型 56GB 装不进 64GB 内存
- 结论：**Wan 路线弃用，改走 LTX-2.3**（见上）。两条路都 0 积分，LTX 画质与稳定性都更好

## 本地视觉预筛：✅ 可用
- 引擎：ollama + `qwen3.5-9b-abliterated-vision`
- 全 20 镜约 175 秒，0 积分；能准确识别「几只」「四脚还是直立」「翅膀还是手」
- 关键坑：必须走 **ollama HTTP API 传图**（CLI 没有 `--image` 参数）。
  不传图做的"测试"是模型在瞎猜，结论无效
