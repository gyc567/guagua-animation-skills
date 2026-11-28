# 调用示例 / Example requests

以下是输入示例，不是已生成案例或测试通过证明。

## 1. 首次文字试用

```text
$guagua-animation-pipeline 本集主题是放风筝，目标70秒、9:16。先提出原创双主角的文字设定，明确肢体和持物方式，再编写无对白故事与分镜供审核。本次不生成媒体。
```

预期：角色文字方案、story.md、shots.json；参考图和视频路径仍为空，不能标记成片完成。

## 2. 单独做编剧

```text
$story-writer 使用本项目已确认的 characters.json，本集主题是过河。检查 series-log.json 的前集钩子，输出70秒无对白故事。
```

## 3. 连续镜头试跑

```text
$guagua-animation-pipeline 角色和分镜已经确认，先做S001到S003的关键帧与动画。请先核实可用模型和费用，预算未确认前不要付费生成。
```

预期：真实素材、模型与任务记录、逐镜审核；质量失败不扩展全片。

## 4. 中断续跑

```text
$guagua-animation-pipeline 检查已有 episode.json 和生成任务，只继续失败或未完成的镜头，保留已审核素材，不重复提交仍在生成的任务。
```

## 5. 剪辑与合集

```text
$video-editor 按已确认 shots.json 和 audio.json 合成单集，输出MP4与可复用时间轴，并检查完整播放。
```

```text
$ops-compiler 使用项目内已审核的第1至6集和记录的高光时间码，制作合集、封面与文案；不要发布。
```

Expected outputs depend on real assets and tool availability. Text-only planning is not evidence of successful media generation.

## 真实产出记录 / Real production record

[episodes/E001-kite](../episodes/E001-kite/) 是一次真实媒体的端到端产出：20 镜全部关键帧通过审核，3 镜动画通过，附可复现的音效与剪辑脚本。

A real end-to-end run with reviewed keyframes, animated clips, a full audio timeline and reproducible editing scripts.

## 最小交接文件 / Minimal handoff files

[minimal-handoff](minimal-handoff/episode.json) 是一个**9秒、3镜的开场片段**，仅演示文件交接，不是完整70秒故事或实际生成案例；默认创作方向未改变。

- [characters.json](minimal-handoff/characters.json)：draft角色文字方案，参考图为空。
- [story.md](minimal-handoff/story.md)：片段动作与时间划分。
- [shots.json](minimal-handoff/shots.json)：连续镜号、起止状态与独立媒体审核状态。
- [audio.json](minimal-handoff/audio.json)：暂定音效入点，实际音频路径为null。
- [episode.json](minimal-handoff/episode.json)：串联上述文件，output_path为null。

将minimal-handoff作为项目根目录读取；本例只可继续文字策划，不能进入剪辑。角色图审核通过后才可开始媒体制作；实际片段生成后重校音效入点。示例不含任何付费任务或已通过媒体。

This 9-second, three-shot opening excerpt demonstrates handoff only. It is not a complete episode or generated-media test. All media paths are null and media states are pending; do not send it straight to an editor.
