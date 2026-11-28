# E001《放风筝》· 呱呱动画制作产物

无对白竖屏短剧（9:16，约 70 秒）的一集完整制作产物。角色为原创双主角反差喜剧：心太软（毛茸茸三花猫）与刚子（彩色鹦鹉）。

> **状态**：关键帧 20/20 全部通过审核；镜头动画 3/20（S001、S002、S004）；成片为**阶段性样片**（3 镜动画 + 17 镜静态关键帧），**不是最终成片**。视频生成额度耗尽，其余镜头待补齐。

## 目录结构

```
episodes/E001-kite/
├── characters.json          # 角色方案 draft-v3（参考图路径、颜色、特征、持物逻辑）
├── story.md                 # 70 秒无对白故事：三个笑点 + 四段剧情 + 结尾钩子
├── shots.json               # 20 镜分镜：起止状态、道具归属、媒体审核状态
├── episode.json             # 本集清单，串联上述文件
├── audio.json               # 音效时间轴：33 条 cue，覆盖全部 20 镜
├── image-prompts.md         # 关键帧提示词、审核结论与作废记录
├── animation-prompts.md     # 镜头动作提示词（英中）、工具限制、试跑与音效剪辑记录
├── keyframes/               # 20 张已审核关键帧，按镜号命名 S001.webp … S020.webp
├── clips/                   # 3 段已审核动画片段 S001.mp4 / S002.mp4 / S004.mp4
├── reference-images/        # 角色参考图（猫、鹦鹉，WebP）
├── rejected/                # 未通过审核的素材，本地保留作对照（不入库）
├── audio/
│   ├── mix-preview.mp3      # 70.000 秒混音成品
│   ├── bgm-xiaokuan.mp3     # 轻快木琴式 BGM
│   └── sfx/                 # 16 个音效素材（MP3）
├── scripts/
│   ├── build_mix.py         # 按 audio.json 渲染混音
│   └── build_final.py       # 按 shots.json 截取拼接成片
└── final-preview.mp4        # 阶段性样片 1080×1920 / 30fps / 70.000 秒
```

## 状态约定

| 字段 | 含义 |
|---|---|
| `image_status` | 关键帧是否通过视觉审核 |
| `video_status` | 动画片段是否通过视觉审核 |
| `status` | 该镜是否双通过（图片与视频均 approved 才为 approved） |
| `source_in_s` / `source_out_s` | 从素材中取用的区间（成片 3 秒，源片段 4.46 秒） |

**未完成 ≠ 已完成**：素材路径为真实文件、状态字段严格区分各阶段，禁止用静帧占位冒充成片。

## 复现剪辑

```bash
# 渲染混音（需 ffmpeg）
python3 scripts/build_mix.py

# 合成成片（缺镜自动用静态关键帧兜底）
python3 scripts/build_final.py            # -> final.mp4
python3 scripts/build_final.py --preview  # -> final-preview.mp4
```

成片参数：1080×1920 / 30fps / MP4 H.264 (crf 20) + AAC 192k / 44.1kHz。
关键帧为 1024×1536 (2:3)，按 `scale=increase` 等比填满后左右各裁 7.8%，角色居中不受影响。
图片统一存为 WebP（q92，无可见画质损失，体积约为 PNG 的 1/8）；音频为 MP3 192k。

## 待办

- [ ] 视频额度恢复后，用纯文字策略重做 S003、S005（此前图生视频把鹦鹉翅膀重绘成"手"握线轮）
- [ ] 逐批扩展 S006–S020 的镜头动画
- [ ] 镜头齐备后运行 `build_final.py` 输出真正的 `final.mp4`
- [ ] 试听混音，微调各轨 `gain_db`
- [ ] 修正 S014/S015 猫前爪略像手的残留瑕疵

## 素材来源

- 关键帧、动画片段：AI 图像/视频生成工具生成，经逐镜视觉审核
- 音效：macOS 系统音效（`/System/Library/Sounds`：Tink / Glass / Ping / Frog）+ 本地 FFmpeg 合成
- BGM：本地 FFmpeg 合成
- 所有提示词见 `image-prompts.md` 与 `animation-prompts.md`
