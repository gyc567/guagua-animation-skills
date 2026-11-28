# Guagua Animation Skills

[简体中文](README.md) · [Installation](docs/INSTALL.md) · [Examples](examples/README.md) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

**Nine Codex / Agent Skills for AI animation production:** eight specialist stages and one orchestrator covering character design, visual storytelling, storyboarding, keyframes, image-to-video clips, sound design, editing and compilations.

The default format is a roughly 70-second, 9:16, dialogue-free visual comedy with contrasting protagonists and a cliffhanger. Bring your own original characters and theme.

**Experimental:** skill structure, links and package integrity have been checked. End-to-end media generation has not been validated. This repository contains workflow instructions, not models, credentials, generated media or a hosted service.

## Start

Clone or download the repository. Copy the nine skill directories into your Codex skills directory (typically `~/.codex/skills/`), checking existing names before copying. Start a new chat. See the [installation guide](docs/INSTALL.md).

```text
Use $guagua-animation-pipeline for an episode about flying a kite. First draft character descriptions, the story and storyboard for review. Do not generate paid images, video or audio yet.
```

Skill instructions are currently in Chinese; you can request outputs in another language. Cross-host compatibility is not verified.

## Skills

| Skill | 中文 | Responsibility |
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

A [minimal handoff example](examples/minimal-handoff/episode.json) demonstrates a 9-second opening excerpt with draft characters and pending media. It is not a generated episode. Text planning may continue without images; media production still requires approved character references.

## Real production record

[episodes/E001-kite](episodes/E001-kite/) is a real production run of this workflow: "Flying a Kite", a dialogue-free contrast comedy between a fluffy calico cat and a colourful parrot, roughly 70 seconds in 9:16 vertical.

| Stage | Status |
|---|---|
| Characters / story / storyboard | 20 shots, timeline continuous from 0 to 70 seconds |
| Keyframes | **20 / 20 passed visual review** |
| Animated clips | 3 / 20 passed (S001, S002, S004) |
| Sound | 16 assets plus a 70-second upbeat BGM, 33 cues covering every shot |
| Editing | Reproducible scripts, output 1080×1920 / 30fps / 70.000 s |

It also records real failures and retries: the image model repeatedly drew the cat upright instead of quadrupedal during airborne shots, and image-to-video redrew the parrot's wing as a hand gripping the spool. Those rejected assets and superseded versions are **all kept under `episodes/E001-kite/rejected/`**, so the before/after difference can be compared frame by frame; the affected shots were redone and the reasons recorded.

Every artefact of this episode is committed: character sheet, story, storyboard, 20 reviewed keyframes, 3 reviewed animated clips, 16 sound assets, the BGM, the mixed audio, the exported preview, reproducible scripts, plus the production log ([docs/production-log](docs/production-log/)) and the security audit report ([docs](docs/)).

See [episodes/E001-kite/README.md](episodes/E001-kite/README.md) for full prompts, per-shot review notes, tool constraints and the audio timeline. The exported film is still a work-in-progress preview (animated shots plus static keyframes), **not a final cut**.

`examples/minimal-handoff` shows file-handoff structure with all media states pending; `episodes/E001-kite` is a genuinely generated, per-shot reviewed run. They serve different purposes.

## What you need

Text planning requires Codex and file access. Images, video and audio require separately available tools and accounts. Editing requires an actual editor or tools such as FFmpeg. Read the relevant tool instructions before execution; model availability and pricing are checked at runtime. The source project's `image2.5` preference is not a claim of model availability; specify your own preferred tools as needed.

The orchestrator tracks episode IDs, shot IDs, character versions, files and review status. It resumes existing work and retries only affected shots. Prompts, generated assets, approved assets and exported videos remain distinct states. See the [workflow contract](guagua-animation-pipeline/references/workflow.md).

No demo film is currently verified. No automatic social publishing or guaranteed consistency, throughput or audience growth is claimed.

## Contribute and license

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Report reproducible issues through the repository Issues tab. Original instructions and documentation are MIT licensed. Third-party characters, trademarks, media and model services are excluded; see [notices](THIRD_PARTY_NOTICES.md).

This is an independent project inspired by a dialogue-free animation workflow, not an official project of or endorsement by the referenced creators or brands.
