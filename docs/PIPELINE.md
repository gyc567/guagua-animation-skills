# 流水线架构（P1/P2 重构后）

## 为什么要重构

2026-11-29 实战暴露的问题：`build_mix.py` / `build_final.py` 在 E001、E002 各存一份并已分叉，`gen_*.py` 只存在于 E002，每换一集都要手工改脚本路径、手工回写状态字段、手工写生产日志。**内容（提示词、音效计划）与逻辑混在代码里，是自动化落地的最大障碍。**

## 重构后的分层

```
episodes/<id>/            数据层：只有内容，没有逻辑
├── story.md              人/LLM 写
├── characters.json       角色设定 + prompt_text（英文提示词块）
├── prompts.json          风格锚点 + 角色描述块 + 逐镜提示词正文
├── video_prompts.json    逐镜动作提示词
├── audio_cues.json       环境底噪 + 逐镜卡点音效（按镜号+相对偏移）
├── shots.json            20 镜（含 static_ok / transition 字段）
├── episode.json          状态、预算、档位、关键镜清单
├── audio_cues.json       ← 见上
└── scripts/              仅两集各有的薄壳（混音、剪辑），调用共享库

tools/                    逻辑层：一处修改，所有集生效
├── pipeline.py           总调度：阶段机 + 断点续跑 + 付费确认闸门 + 预算闸门
├── lib/
│   ├── xyq.py            小云雀 CLI 客户端（提交/轮询/下载/重查）
│   ├── render.py         提示词渲染（数据 → 最终提示词）
│   ├── video.py          规范化与剪辑合成（切在动作上/叠化/Ken Burns/插值）
│   ├── audio.py          音效排布与混音（分层底噪/J-cut/BGM 闪避）
│   ├── qc.py             三张量化验收表 + 成片硬性检查
│   └── budget.py         价格表、预检、台账
├── fetch_sfx.py          Mixkit 免费音效抓取
├── xyq_preflight.py      预算预检
├── new_episode.sh        新集脚手架
└── migrate_*.py          一次性迁移工具（内联代码 → 数据）
```

## 阶段与闸门

| 阶段 | 花费 | 闸门 | 产出 |
|---|---|---|---|
| `plan` | 0 | 输入完整性 + 模型探测 | 预算预估与缺口提示 |
| `keys` | 图像 | **需 `--confirm`** + 余额足够 | 关键帧 + manifest + 待人工审的关键镜清单 |
| `anim` | 视频 | **需 `--confirm`** + 余额足够 | 镜头片段 + manifest |
| `sound` | 0 | — | 混音 + 逐镜 RMS 覆盖表 |
| `cut` | 0 | — | 成片 |
| `verify` | 0 | — | 三张验收表 + 成片硬性检查 + `verify-report.json` |
| `pack` | 0 | — | 更新 `episode.json`、写生产日志、成本台账 |

**付费确认**：按用户要求，`keys`/`anim` 必须显式 `--confirm` 才会提交；`--dry-run` 只打印计划。
**人工审核**：关键镜清单写在 `episode.json.key_shots`，生成后由人工确认，未确认前不得标记为通过。
**预算**：每次付费前查实时余额，不足则拒绝提交并给出降级方案；实际消耗写进 `cost-ledger.json`。

## 用法

```bash
# 看预算与缺口（不花钱）
python3 tools/pipeline.py E003-lantern --stage plan

# 生成关键帧（花钱，需确认）
python3 tools/pipeline.py E003-lantern --stage keys --confirm

# 生成镜头动画（花钱，需确认）
python3 tools/pipeline.py E003-lantern --stage anim --confirm

# 混音 → 剪辑 → 验收 → 记账（不花钱）
python3 tools/pipeline.py E003-lantern --stage sound
python3 tools/pipeline.py E003-lantern --stage cut
python3 tools/pipeline.py E003-lantern --stage verify
python3 tools/pipeline.py E003-lantern --stage pack
```

## 复现性验证

重构后 E001、E002 用共享库重跑，指标与重构前一致：
- E002：切点最大帧差 28.7、>30 的帧 0、逐镜 RMS 全达标、70.000 秒
- E001：切点最大帧差 26.9、逐镜 RMS 全达标、70.000 秒

## 仍然无法代码化的部分

故事创意、笑点设计、逐镜内容、**视觉审核的语义判断**、档位与预算的分配决策。
流水线把这些收敛为"两处人工闸门"（付费确认、关键镜审核），其余全部自动化。
