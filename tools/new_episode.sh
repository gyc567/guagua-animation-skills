#!/usr/bin/env bash
# 新集脚手架：一键生成一集的目录结构与可复现脚本。
#
# 用法：
#   tools/new_episode.sh E003-lantern "提灯夜行"
#
# 生成：
#   episodes/<id>/{story.md,characters.json,shots.json,README.md}
#   episodes/<id>/scripts/{prompts.py,gen_keyframes.py,gen_videos.py,build_mix.py,build_final.py,xyq_job.py}
#   episodes/<id>/{reference-images,keyframes,clips,audio,xyq_output}
#
# 脚本从 E002 原样复制，已按"脚本所在 episode 根目录"自解析路径，可直接改 prompts.py 后运行。

set -euo pipefail

EP_ID="${1:-}"
EP_TITLE="${2:-}"

if [[ -z "$EP_ID" || -z "$EP_TITLE" ]]; then
  echo "用法: $0 <episode-id> <标题>" >&2
  exit 1
fi

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$REPO/episodes/E002-forest/scripts"
DEST="$REPO/episodes/$EP_ID"

if [[ -e "$DEST" ]]; then
  echo "已存在: $DEST" >&2
  exit 1
fi

mkdir -p "$DEST"/{scripts,reference-images,keyframes,clips,audio,xyq_output}
cp "$SRC"/*.py "$DEST/scripts/"

cat > "$DEST/story.md" <<EOF
# ${EP_TITLE}：70 秒无对白故事（草稿 v1）

> 角色版本：沿用 draft-v4（胖橘 / 翠翠），新增角色需在 characters.json 中定义。
> 状态：story_draft = true；纯文字方案，未经审核，未生成任何媒体。

## 一句话剧情
（待填）

## 情绪曲线
（待填）

## 主要笑点（每个均有铺垫、动作、结果）
1. （待填）
2. （待填）
3. （待填）

## 四段剧情与时间
| 段落 | 时间 | 内容 |
|---|---|---|
| 一 | 0—18 秒 | |
| 二 | 18—38 秒 | |
| 三 | 38—65 秒 | |
| 四 | 65—70 秒 | |

## 结尾钩子与下一集承接
（待填）

## 检查
- 时间合计 70 秒；无对白；肢体一致；三类危险不与前集重复；性格未反转。
EOF

cat > "$DEST/characters.json" <<'EOF'
{
  "version": "draft-v4",
  "status": "pending-review",
  "note": "A/B 沿用 E001 draft-v4；新增角色在此定义并生成参考图",
  "characters": []
}
EOF

cat > "$DEST/shots.json" <<'EOF'
{
  "episode_id": "REPLACE_ME-draft",
  "fps": 30,
  "target_duration_s": 70,
  "shots": []
}
EOF

cat > "$DEST/README.md" <<EOF
# ${EP_TITLE} · 呱呱动画制作产物

> 状态：待生成。故事、分镜、关键帧、镜头动画、成片状态随进度更新。

## 复现步骤
\`\`\`bash
cd episodes/$EP_ID
python3 scripts/gen_keyframes.py     # 关键帧（约 3 积分/张）
python3 scripts/gen_videos.py        # 镜头动画（默认最省档位）
python3 scripts/build_mix.py         # 音效与混音
python3 scripts/build_final.py       # 成片
\`\`\`

生成前先做预算预检：
\`\`\`bash
python3 tools/xyq_preflight.py --shots episodes/$EP_ID/shots.json
\`\`\`
EOF

cat > "$DEST/.gitignore" <<'EOF'
xyq_output/
EOF

echo "已创建: $DEST"
echo "下一步："
echo "  1. 填 story.md 与 shots.json（分镜阶段标出 static_ok 镜头）"
echo "  2. 改 scripts/prompts.py 里的关键帧提示词"
echo "  3. python3 tools/xyq_preflight.py --shots episodes/$EP_ID/shots.json"
echo "  4. python3 scripts/gen_keyframes.py && python3 scripts/gen_videos.py"
