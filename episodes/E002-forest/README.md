# E002《森林大逃亡》· 呱呱动画制作产物

E001《放风筝》续集。无对白竖屏短剧（9:16，70 秒）：被鸟群丢进森林的胖橘和翠翠迷路遇狼，靠急智和意外连锁一路被追一路搞笑，最后借一窝黄蜂反杀，逃向森林尽头的灯光。

> **状态**：故事与分镜已确认；关键帧 **20/20** 通过；镜头动画 **16/20** 通过（S009/S010/S014/S019 因小云雀积分额度耗尽未生成，成片用静态关键帧兜底）；`final.mp4` 为 **1080×1920 / 30fps / 70.000 秒**，已含混音音轨，**是阶段性成片但四个镜头为静态兜底，不算全动画终版**。

## 目录结构

```
episodes/E002-forest/
├── story.md               # 故事草稿 v1（已确认）
├── characters.json        # 角色表：A/B 沿用 draft-v4，新增 C 灰狼
├── shots.json             # 20 镜分镜：起止状态、道具、媒体审核状态
├── audio.json             # 音效时间轴：31 条 cue
├── image-prompts.md       # 关键帧提示词与生成记录
├── reference-images/      # cat/parrot v4 参考图 + wolf-ref.png（灰狼参考图）
├── keyframes/             # 20 张关键帧 S001.png … S020.png
├── clips/                 # 16 段镜头动画 S001.mp4 … S020.mp4（缺 4 镜）
├── audio/
│   ├── sfx/               # 复用 E001 音效 + 5 个本集合成音效（兜底用）
│   ├── sfx_mixkit/        # 33 条 Mixkit 免费真实录音 + catalog.json + SOURCES.md
│   └── mix-preview.mp3    # 70.000 秒混音（65 条 cue，逐镜 RMS 覆盖表）
├── scripts/
│   ├── prompts.py         # 20 镜关键帧提示词库
│   ├── gen_keyframes.py   # 关键帧批量生成（断点续跑）
│   ├── gen_videos.py      # 镜头动画批量生成（断点续跑）
│   ├── build_mix.py       # 音效合成与混音
│   └── build_final.py     # 成片合成
├── final.mp4              # 成片 1080×1920 / 30fps / 70.000 秒
├── keyframes-manifest.json / clips-manifest.json   # 小云雀任务 ID 与产物映射
└── xyq_output/            # 小云雀原始下载目录（可清理）
```

## 复现步骤

```bash
cd episodes/E002-forest

# 1. 关键帧（20 张，需小云雀积分；约 66 积分）
python3 scripts/gen_keyframes.py

# 2. 镜头动画（每镜 4 秒；约 16–80 积分/镜，取决于模型档位）
export XYQ_VIDEO_MODEL="Seedance_2.0_mini_lite"   # Seedance 2.0 Mini 体验版，最省
export XYQ_VIDEO_RES=""                        # 该模型不传分辨率
python3 scripts/gen_videos.py

# 3. 混音 + 成片（本地，不消耗积分）
python3 scripts/build_mix.py      # 输出逐镜 RMS 覆盖表，任一镜头偏弱即视为缺音效
python3 scripts/build_final.py    # 拼接 + 限幅封装

# 音效素材（首次或补素材时；Mixkit 免费音效，可商用无需署名）
python3 ../../tools/fetch_sfx.py --out audio/sfx_mixkit --select ../../tools/sfx_manifest_e002.txt
```

## 生成记录

| 环节 | 结果 | 说明 |
|---|---|---|
| 故事 | 20 镜 / 70 秒 | 四段 15+23+24+8，三大笑点由"长尾羽"改为"翅膀"逻辑同源 |
| 灰狼参考图 | 1 张 | 智能图片V2.5 Pro，1:1，含四视图与三表情，附体型对比 |
| 关键帧 | 20/20 | 1K 9:16，模型 智能图片V2.5 Pro，effort medium，每张约 3 积分 |
| 镜头动画 | 16/20 | Seedance 2.5 720p（S001）、480p（S002）、Seedance 2.0 Mini（S003 等 13 镜）、Wan 3.0（S004） |
| 音效 | **65 cue** | 33 条 Mixkit 真实录音（狼嚎/水花/蜂群/猫叫/脚步/环境底噪）+ 复用 BGM（带闪避）；逐镜 RMS 覆盖表验证 20/20 有声 |
| 转场 | 19 个切点 | 切在动作峰值 + 8 帧叠化 + J-cut 0.22s；切点最大帧差 46.5→25.7，全片最大帧差 50.3→28.7 |
| 成片 | 70.000 秒 | 1080×1920 / 30fps / crf 20 / AAC 192k，无黑帧，混音均值 -30.4dB |

## 已知问题

- **S009 / S010 / S014 / S019 为静态关键帧**：积分额度耗尽（余额不足），成片用静态帧兜底，四个镜头无动作。补足积分后重跑 `gen_videos.py` 再 `build_final.py` 即可升级为全动画版。
- **画质档位不统一**：S002 为 480p，其余为 720p，成片统一缩放到 1080×1920 后无可见差异，但源文件本身有别。
- **转场仍是叠化妥协**：19 个切点的前后画面来自互不相关的生成结果，叠化只是把跳变摊薄，不是真正匹配。若要根治，需在生成阶段让相邻镜共享首尾帧（同图生视频时把上一镜末帧作为下一镜首帧输入），代价是额外的生成次数。
- **画面带 "AI生成" 水印**：小云雀账号级 AIGC 标注默认开启，与 E001 素材一致，未做改动。
- **音效为 Mixkit 免费素材**：33 条真实录音来自 Mixkit（Mixkit Sound Effects Free License，可商用、无需署名），来源逐条记录在 `audio/sfx_mixkit/SOURCES.md`；另有 5 个 FFmpeg 合成音效作为兜底，仍在库中但主音轨未使用。
- **响度**：成片实测 mean -30.4 dB / peak -2.4 dB（留足 AAC 编码余量，无削波）。
