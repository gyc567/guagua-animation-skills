# 本地后端实验记录（2026-11-30）

## 本地出图：✅ 可用
- 引擎：ComfyUI 0.46.3 + Z-Image Turbo（`z_image_turbo_bf16` + `qwen_3_4b` + `ae`）
- 实测：文生图 1024² 约 69 秒；img2img 576×1024 约 18 秒，**0 积分**
- 关键坑：
  1. MPS 上尺寸必须对齐 16 的倍数，且 **img2img 的参考图要先缩放到目标尺寸**，否则 VAEDecode 报
     `MPSGaph does not support tensor dims larger than INT_MAX`（实为形状不合法）
  2. img2img 起点必须用**同场景的已有关键帧**，用角色设定表会继承白底、丢掉整个场景
- 产物对比：本地版与云端版在角色、场景、构图上均可对齐，画质略软（576 放大到 1152）

## 本地生视频：⚠️ 通路通但画质崩坏（暂不可用于生产）
- 引擎：Wan 2.2 TI2V-5B fp16（`wan2.2_ti2v_5B_fp16` + `wan2.2_vae` + `umt5_xxl_fp8`）
- 10 步 / 320×576 / 33 帧：前两帧正常，第 3 帧起出现彩虹色错变（`local-wan5b-S020-10steps.mp4`）
- 20 步 / 480×832 / 49 帧：整段损坏，帧间差异均值 22（`local-wan5b-S020-20steps-corrupted.mp4`）
- 原因判断：官方只提供 fp16 权重（无 bf16），MPS 在 fp16 下高分辨率数值溢出；不是步数问题
- 14B 双模型路线也不通：fp8 权重 MPS 不支持（`Float8_e4m3fn` 无法转 MPS 后端），
  转 fp16 后双模型 56GB 装不进 64GB 内存
- 结论：**视频继续走小云雀**（Mini 档 4 积分/秒）。若要恢复本地视频，需另找 bf16 权重
  或换 LTX-Video 等 bf16 原生模型并重新验证

## 本地视觉预筛：✅ 可用
- 引擎：ollama + `qwen3.5-9b-abliterated-vision`
- 全 20 镜约 175 秒，0 积分；能准确识别「几只」「四脚还是直立」「翅膀还是手」
- 关键坑：必须走 **ollama HTTP API 传图**（CLI 没有 `--image` 参数）。
  不传图做的"测试"是模型在瞎猜，结论无效
