# 安全审计报告：guagua-animation-skills

- **审计对象**：https://github.com/gyc567/guagua-animation-skills
- **审计时间**：2026-11-28
- **审计方式**：静态全文阅读 + 关键词模式扫描 + GitHub API 清单/字节数校验 + 上游 fork 逐文件 diff
- **执行摘要**：安全评分 **96 / 100**；P0 **0** 项，P1 **0** 项，信息性提醒 **4** 项
- **审计结论**：**P2 可用**，已按用户级安装到 `~/.workbuddy/skills/`

---

## P0 阻断项

无。未发现下载即执行、敏感文件读取外送、破坏性命令或编码隐藏载荷。

## P1 需关注项

无。未发现自动全局安装依赖、写入 shell 配置、第三方中转服务或 `git+https` 直接安装。

## 信息性提醒（非风险项）

1. **Fork 与上游**：`gyc567/guagua-animation-skills` 是 `weibo-job/guagua-animation-skills` 的 fork（创建于 2026-11-28，pushed_at 与上游一致）。README 的 Issues 链接和 `docs/INSTALL.md` 的 clone 地址均指向上游 `weibo-job`。逐文件比对确认 **36/36 文件与上游完全一致，无任何植入或修改**（`diff -rq` 退出码 0）。
2. **实验性工作流**：作者明确声明尚未完成真实媒体生成端到端实测，仓库不含模型、密钥或成片；不应把提示词/文字示例当作已生成的素材或成片。（**2026-11-28 更新**：本仓库 `episodes/E001-kite/` 已补入一次真实媒体的端到端产出记录，关键帧 20/20 通过审核、动画片段 3/20 通过，成片仍为阶段性样片；原声明针对的是技能仓库本身。）
3. **工具与模型依赖**：技能文本提到 `image2.5` 偏好及 CapCut / ChatCut / Remotion / FFmpeg 等可选工具，仅为运行时的能力建议，不捆绑、不自动安装、不保证可用；实际模型、参数、价格须在运行时核实。
4. **通用名称技能**：`story-writer`、`video-editor`、`ops-compiler` 等名称较通用，本次安装前已确认本机无同名技能；将来与其他技能包合并时需先比对备份，避免覆盖。

---

## 详细检查结果

### 文件与内容

- GitHub API 递归清单：36 个 blob，全部为 Markdown / YAML / JSON / 文本配置文件，**无脚本、无可执行文件、无二进制文件**。
- 已完整阅读全部 36 个文件：9 个 `SKILL.md`、9 个 `agents/openai.yaml`、1 个 `references/workflow.md`、5 个最小交接示例、README（中英）、安装/贡献/安全/第三方说明、LICENSE、`.gitignore`、3 个 GitHub Issue/PR 模板。
- 9 个 SKILL.md 均含合法 `name` / `description` 前置元数据；相对引用（references、agents）均存在。
- 内容全部为动画创作流程的文字指令与交接字段定义，状态约束明确（draft/pending/approved 区分，不把文字稿冒充媒体成果，不自动发布社交平台）。

### 命令与危险模式扫描

- 模式扫描覆盖 `curl|wget|sudo|rm -rf|base64|.ssh|.env|api[_-]?key|token|secret|pip install|npm i|npx|clawhub|eval|exec(|subprocess|.zshrc|.bashrc`。
- 唯一命中：`SECURITY.md` 中一句英文提示「不要在公开报告里粘贴 secrets」，属于安全建议，非危险行为。
- 无下载即执行、无敏感文件读取、无凭据写入、无 shell 配置修改、无破坏性命令。

### 网络与远程脚本

- 技能正文不包含任何网络请求、远程脚本调用或第三方中转服务。
- 审计与安装过程仅从 `api.github.com` 获取元数据、从 `raw.githubusercontent.com` 下载原文；未运行仓库中的任何命令。

### 依赖与包核查

- 无 Python/npm 包依赖声明，无需 PyPI/npm 包存在性核查。
- 提到的图像/视频/音频/剪辑工具均需使用者自行配置与授权，技能不会代替调用或凭空声称已生成媒体。

### 完整性校验

- 36/36 文件实际字节数与 GitHub API blob size **逐一一致**（`mismatches: []`）。
- 安装目录：`/Users/jie/.workbuddy/skills/` 下 9 个技能目录，共 19 个文件；与审计副本 **SHA-256 与字节数完全一致**（`mismatches: []`）。
- 上游 fork 比对：36/36 文件逐字节相同，无植入内容、无版本矛盾、无额外命令机制。

### 安装结果

已安装 9 个技能（均为用户级）：

| 技能 | 职责 |
|---|---|
| `guagua-animation-pipeline` | 总调度与断点续跑（含 references/workflow.md） |
| `character-bible` | 角色设定与参考图 |
| `story-writer` | 无对白剧情与悬念 |
| `visual-comedy-director` | 分镜、节奏与连续性 |
| `scene-generator` | 关键帧提示词与图片 |
| `animation-prompt` | 动作提示词与视频片段 |
| `sound-designer` | 音效、音乐与卡点 |
| `video-editor` | 单集剪辑、混音与验收 |
| `ops-compiler` | 合集、高光、封面与文案 |

每个目录均保留 `SKILL.md` 与 `agents/openai.yaml`（总调度另有 `references/workflow.md`）。未安装仓库级 README、示例与 CI 模板，因为它们不是技能运行所需文件。

---

## 总体建议

可以放心使用。建议先按作者推荐做零成本的文字试用：

```text
$guagua-animation-pipeline 本集主题是放风筝。先完成角色文字方案、故事和分镜供我审核，本次不调用图片、视频或音频生成工具。
```

确认文字方案后，再明确工具、预算与生成范围，先跑少量连续镜头；付费生成前核实模型可用性与实际报价。新技能可能需要重载会话后才会被触发。

## 审计结论

**P2 可用**——纯文档型技能，无自动执行的危险操作，与上游逐字节一致，完整性校验通过。
