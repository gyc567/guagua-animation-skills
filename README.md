# Guagua Animation Skills · 无对白动画创作技能

[English](README.en.md) · [安装指南](docs/INSTALL.md) · [使用示例](examples/README.md) · [贡献指南](CONTRIBUTING.md) · [MIT License](LICENSE)

面向 **OpenAI Codex / Agent Skills** 的 AI 动画制作工作流：用 **8 个专业环节 Skill + 1 个总调度 Skill**，组织角色设计、无对白编剧、分镜、关键帧、图生视频、音效配乐、剪辑合成与连载合集。

默认创作方向是双主角反差、视觉喜剧、约 70 秒、9:16 竖屏和结尾悬念。可以替换成自己的原创角色与主题。

> **项目状态：实验性工作流指令。** 已检查技能格式、引用和文件完整性；`episodes/` 下提供一次真实媒体的端到端实测记录（含已审核关键帧与动画片段），但镜头动画尚未全部完成。仓库不附带模型、API 密钥或成片，不承诺一键成功、角色绝对一致或流量结果。

## 适合谁

- 希望用 Codex 组织 AI 短动画制作的创作者。
- 需要固定角色、逐镜生成、素材审核和断点续跑的团队。
- 希望单独使用编剧、分镜、声音或剪辑环节的人。

## 快速开始

1. 克隆仓库或从 GitHub 的 **Code → Download ZIP** 下载。
2. 将下表中的 9 个文件夹安装到 Codex 技能目录，已有同名技能先比较备份，具体见[安装指南](docs/INSTALL.md)。
3. 打开新的 Codex 聊天，先运行不产生媒体费用的文字试用：

```text
$guagua-animation-pipeline 本集主题是放风筝。先完成角色文字方案、故事和分镜供我审核，本次不调用图片、视频或音频生成工具。
```

有已确认角色图和可用工具后，再明确生成范围和预算，试做少量连续镜头，审核通过再扩展全片。[更多示例](examples/README.md)。

## 9 个 Skill

| Skill / 入口 | 职责 | English |
|---|---|---|
| [`guagua-animation-pipeline`](guagua-animation-pipeline/SKILL.md) | 总调度与断点续跑 | Orchestration and resume |
| [`character-bible`](character-bible/SKILL.md) | 角色设定与参考图 | Character bible and references |
| [`story-writer`](story-writer/SKILL.md) | 无对白剧情与悬念 | Visual story and cliffhanger |
| [`visual-comedy-director`](visual-comedy-director/SKILL.md) | 分镜、节奏与连续性 | Storyboard and continuity |
| [`scene-generator`](scene-generator/SKILL.md) | 关键帧提示词与图片 | Keyframe prompts and images |
| [`animation-prompt`](animation-prompt/SKILL.md) | 动作提示词与视频片段 | Motion prompts and clips |
| [`sound-designer`](sound-designer/SKILL.md) | 音效、音乐与卡点 | Sound design and timing |
| [`video-editor`](video-editor/SKILL.md) | 单集剪辑、混音与验收 | Episode editing and QA |
| [`ops-compiler`](ops-compiler/SKILL.md) | 合集、高光、封面与文案 | Compilations and highlights |

## 工作流

```text
角色设定 → 故事 → 分镜 → 关键帧 → 单镜头动画 → 声音校准 → 单集 MP4
                                                               ↓
                                                     多集成片 → 合集
```

总调度复用已确认资产并记录任务状态；失败只重做受影响镜头。各步骤通过集号、镜号、角色版本和素材路径交接。详细字段见[工作流契约](guagua-animation-pipeline/references/workflow.md)。

## 真实产出记录 / Real production record

[episodes/E001-kite](episodes/E001-kite/) 是用本套工作流产出的一集真实制作记录，主题《放风筝》——胖橘（橘色虎斑猫）与翠翠（灰色非洲灰鹦鹉）的无对白反差喜剧，约 70 秒、9:16 竖屏。

| 项目 | 状态 |
|---|---|
| 角色方案 / 故事 / 分镜 | 20 镜，时间轴 0–70 秒连续无空隙 |
| 角色形象 | **draft-v4**（2026-11-29）：胖橘改为橘色虎斑猫、翠翠改为灰色非洲灰鹦鹉 |
| 关键帧 | draft-v3 时期 20 / 20 通过视觉审核；**v4 形象更新后全部待重做**（旧帧留存对照） |
| 镜头动画 | draft-v3 时期 3 / 20 通过（S001、S002、S004），已随 v4 作废待重做 |
| 音效 | 16 个素材 + 70 秒轻快 BGM，33 条 cue 覆盖全部镜头 |
| 剪辑 | 可复现脚本，输出 1080×1920 / 30fps / 70.000 秒 |

它记录了一次真实的制作过程，包括**失败与重做**：图像工具在"猫腾空"场景反复把角色画成直立人形，图生视频把鹦鹉的翅膀重绘成"手"握线轮。这些不合格素材与被取代的旧版本**全部保留在 `episodes/E001-kite/rejected/`**，可逐张对照重做前后的差异，对应镜头已重做并记录原因。

本集的全部产出物均已入库：角色方案、故事、分镜、20 张已审核关键帧、3 段已审核动画片段、16 个音效素材、BGM、混音成品、成片样片、可复现脚本，以及制作过程日志（[docs/production-log](docs/production-log/)）与安全审计报告（[docs](docs/)）。

完整提示词、逐镜审核结论、工具限制与音效时间轴见 [episodes/E001-kite/README.md](episodes/E001-kite/README.md)。2026-11-29 已用新流程重做该集音轨（Mixkit 真实音效、49 条 cue、逐镜 RMS 覆盖达标）与剪辑（切在动作上 + 8 帧叠化 + J-cut + 静态镜 Ken Burns），输出 `final.mp4`（1080×1920 / 30fps / 70.000 秒）；但该集画面仍是 **draft-v3 形象**且镜头动画只有 3/20，因此是**剪辑与声音达标的阶段性成片**，角色形象与镜头数量仍待补齐。

`examples/minimal-handoff` 演示的是文件交接结构、媒体状态全部为 pending；`episodes/E001-kite` 是真实生成并逐镜审核过的产出，两者定位不同。

[episodes/E002-forest](episodes/E002-forest/) 是 E001 的续集《森林大逃亡》，用**小云雀 CLI**（`@pippit-dev/cli`）跑通的第二次端到端实测：灰狼参考图 1 张 + 关键帧 **20/20** + 镜头动画 **16/20**（四镜因积分额度耗尽用静态关键帧兜底）+ 31 条音效 cue，输出 `final.mp4`（1080×1920 / 30fps / 70.000 秒）。该集同时产出了可复现的批量生成脚本与实测价格表，见上节。

## 流水线

媒体生产已脚本化，入口在 `tools/pipeline.py`：

```bash
python3 tools/pipeline.py <集ID> --stage plan          # 预算预估（0 成本）
python3 tools/pipeline.py <集ID> --stage keys --confirm # 关键帧（付费，需确认）
python3 tools/pipeline.py <集ID> --stage anim --confirm # 镜头动画（付费，需确认）
python3 tools/pipeline.py <集ID> --stage sound|cut|verify|pack   # 混音/剪辑/验收/记账（0 成本）
python3 tools/pipeline.py <集ID> --stage doctor        # 各后端体检
```

阶段可断点续跑，付费前查余额并要求 `--confirm`，验收用三张量化表（逐镜 RMS、切点帧差、爆点突出度）。各集只留数据文件，逻辑集中在 `tools/lib/`，改一处全集生效。架构见 [docs/PIPELINE.md](docs/PIPELINE.md)。

### 本地模型：默认不启用，需显式指定

本地能力（ComfyUI 生图/生视频、ollama 视觉预筛）与云端能力**完全隔离**，默认链路一次都不会碰：

```bash
python3 tools/pipeline.py <集ID> --stage keys --provider local   # 本地 ComfyUI 出图，0 积分
python3 tools/pipeline.py <集ID> --stage anim --provider local   # 本地 Wan 2.2 出视频，0 积分
python3 tools/pipeline.py <集ID> --stage review --provider local # 本地视觉模型预筛（本地阶段，需显式授权）
```

- `--provider` 默认 `cloud`（小云雀，按积分）；只有显式写 `--provider local` 才走本地
- 本地后端不可用时**直接报错退出，不静默回退云端**
- `review` 阶段用本地视觉模型，**不在默认阶段链里**，必须显式 `--stage review --provider local`
- 目录分层：`tools/lib/` 共享核心（云端与本地都用）、`tools/local/` 本地专用（懒加载，本地依赖缺失不会影响云端路径）

## 依赖与实际交付

| 环节 | 需要的能力 | 无相应工具时 |
|---|---|---|
| 角色文字、剧本、分镜 | 能加载 Skill 的 Codex 与本地文件读写 | 可完成文字方案 |
| 角色图、关键帧 | 可用图像生成工具及参考图支持 | 只能交提示词，标记待生成 |
| 动画片段 | 可用视频生成工具及账户授权 | 不把关键帧冒充视频 |
| 声音 | 可用音频库或生成工具与使用许可 | 明确缺失音频 |
| 剪辑 | 实际可用剪辑工具，如本地 FFmpeg 或已连接编辑器 | 不宣称已导出 MP4 |

具体模型、尺寸、时长、价格和工具能力在执行时核实。技能中保留了原项目的 `image2.5` 图像模型偏好；这不是可用性声明，其他使用者可在请求中指定自己的工具与模型。无法选择或验证时须明确说明。

### 小云雀 CLI 实测价格与选型（2026-11-29）

本仓库 E002 用小云雀 CLI（`@pippit-dev/cli`）跑通全流程，实测单价如下，**同一档位的价差可达 5 倍，选型直接决定能否跑完整集**：

| 用途 | 命令与档位 | 实测单价 | 说明 |
|---|---|---|---|
| 关键帧 | `generate-image --model "智能图片V2.5 Pro" --resolution 1K --ratio 3` | 约 3 积分/张 | 20 镜全片约 60–70 积分 |
| 镜头动画 | `generate-video --model Seedance_2.5 --resolution 720p` | 约 20 积分/秒（4 秒片约 80 积分） | 画质最好，最贵 |
| 镜头动画 | `generate-video --model Seedance_2.5 --resolution 480p` | 约 12 积分/秒（约 48 积分） | 720p 的一半价格 |
| 镜头动画 | `generate-video --model wan3.0` | 约 14 积分/秒（约 56 积分） | 表现稳定 |
| 镜头动画 | `generate-video --model "Seedance_2.0_mini_lite"`（Seedance 2.0 Mini 体验版） | **约 4 积分/秒（约 16 积分）** | 最省档位，默认首选 |

规则已写入 [scene-generator](scene-generator/SKILL.md)、[animation-prompt](animation-prompt/SKILL.md) 与[工作流契约](guagua-animation-pipeline/references/workflow.md)：默认用最便宜档位铺满全片，余额再花在少数关键镜头；预算不足时按"笑点镜头 → 动作镜头 → 静态铺垫镜头"降级，兜底镜头用关键帧填充并在成片中写明。模型 key 必须来自 `pippit-tool-cli model list` 的完整 key，不自行拼接。

完整复盘、SOP 与成本模型见 **[docs/COST-OPTIMIZATION.md](docs/COST-OPTIMIZATION.md)**；生成前用 `tools/xyq_preflight.py` 做预算预检：

```bash
python3 tools/xyq_preflight.py --shots episodes/E002-forest/shots.json
```

每集可保存 `characters.json`、`story.md`、`shots.json`、`audio.json`、`episode.json`、实际图片/视频/音频和剪辑时间轴。只有真实导出并完成视听检查，才标记成片完成。

## 边界与常见问题

- **是否免费？** Skill 文本按 MIT 开源；外部模型与编辑服务可能收费。
- **能否直接一键出片？** 需要完成工具配置、角色确认和试跑，不能仅凭安装保证成功。
- **是否支持其他 Agent？** 使用标准 `SKILL.md` 结构，但目前面向 Codex；其他宿主兼容性未验证。
- **是否已经有演示成片？** 目前没有经过验证的公开演示，不将文字示例称为生成案例。
- **是否自动发布？** 默认只交付素材和视频，不自动发布社交平台。
- **为什么叫 Guagua？** 项目工作流源于对“呱呱历险记”类无对白动画制作方法的整理；这是独立项目，不代表相关账号或品牌授权、合作或背书。使用者应采用自己拥有权利或获授权的角色与素材。

## 参与与授权

通过 [Issues](https://github.com/weibo-job/guagua-animation-skills/issues) 报告可复现的问题或建议；提交前阅读[贡献指南](CONTRIBUTING.md)和[安全说明](SECURITY.md)。

本仓库原创技能指令与文档采用 [MIT](LICENSE) 许可。第三方角色、商标、音乐、图片、视频与模型服务不因本仓库开源而获得授权，详见[第三方说明](THIRD_PARTY_NOTICES.md)。

检索关键词：Codex Skills、Agent Skills、AI animation、visual storytelling、storyboard、image-to-video、character consistency、sound design、无对白动画、AI 短剧、分镜、角色一致性。
