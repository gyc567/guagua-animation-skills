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
