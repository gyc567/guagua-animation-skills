# E003《夜市开张》· 呱呱动画制作产物

E001《放风筝》→ E002《森林大逃亡》之后的第三集。无对白竖屏短剧（9:16，70 秒）：两人逃出狼群后走进一座自己开张的森林夜市，被机关推上台"表演"——一个被弹簧踏板弹着跳舞，一个被旋转风车追着绕圈。

> **状态**：故事、分镜、角色、提示词、音效计划、混音轨全部就绪（0 成本部分 100% 完成）；**关键帧与镜头动画待积分充值后生成**（需约 288 分）。本集是流水线重构后的第一条试点集。
> **不引入新角色**：夜市的全部"演员"都是机关道具（灯笼、铜锣、弹簧踏板、旋转风车、彩带机、泡泡机），笑点全部来自机关推着两个主角的身体本能。

## 目录结构

```
episodes/E003-nightmarket/
├── story.md               # 故事草稿 v1（四大段 + 三个笑点 + 结尾钩子）
├── characters.json        # 角色表：A/B 沿用 draft-v4，prompt_text 内置英文提示词块
├── prompts.json           # 风格锚点 + 角色描述块 + 20 镜关键帧提示词
├── video_prompts.json     # 20 镜动作提示词 + 全局约束
├── audio_cues.json        # 4 段环境底噪 + 53 条卡点音效（按镜号与相对偏移）
├── shots.json             # 20 镜分镜（含 static_ok 与转场字段）
├── episode.json           # 状态、预算、档位、关键镜清单
├── reference-images/      # 猫与鹦鹉的 v4 参考图（复用 E001）
├── audio/sfx_mixkit/      # 22 条 Mixkit 免费真实录音 + SOURCES.md
├── audio/mix-preview.mp3  # 70.000 秒混音
├── scripts/               # build_mix.py / build_final.py（调用共享库）
└── final.mp4              # 待生成
```

## 流水线执行

```bash
cd ~/code/guagua-animation-skills
python3 tools/pipeline.py E003-nightmarket --stage plan          # 预算预估
python3 tools/pipeline.py E003-nightmarket --stage keys --confirm # 关键帧（付费，需确认）
python3 tools/pipeline.py E003-nightmarket --stage anim --confirm # 镜头动画（付费，需确认）
python3 tools/pipeline.py E003-nightmarket --stage sound|cut|verify|pack
```

## 笑点与预算策略

| 笑点 | 镜号 | 机制 | static_ok |
|---|---|---|---|
| 被弹着跳舞 | S006–S007 | 后跳踩中旧弹簧踏板，被连弹三下踩上锣点 | 否（动画） |
| 被风车追着唱 | S008–S011 | 翅膀带响铃铛 → 风车加速 → 追着绕柱 → 彩带缠翼 | 部分（S010 静态） |
| 机关加戏 | S012–S017 | 布幔掀开，锣鼓与彩纸泡泡齐飞，两人被机关"编排" | 部分（S016 静态） |

6 镜标为 `static_ok`（铺垫与静场），视频预算集中在 14 个动作镜与笑点镜：约 228 分；关键帧 20 张约 60 分；合计约 **288 分**。

## 已知缺口

- 关键帧与 14 段镜头动画未生成（余额不足），成片未产出。
- Mixkit 无鹦鹉素材，翠翠的叫声用鸟鸣类拟声代替；狼/熊等动物声同理。
