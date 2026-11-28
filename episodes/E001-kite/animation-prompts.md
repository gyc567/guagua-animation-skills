# 镜头动画动作提示词（E001《放风筝》，draft-v3）

- 依据：shots.json + 已审核关键帧（image_status=approved）+ story.md
- 画风锚点：暖色 3D 卡通、心太软=毛茸茸三花猫穿红毛衣（四足、不直立）、刚子=彩色鹦鹉（双脚与喙、翅膀不持物）
- 无对白：嘴部只做惊呼/紧张表情，不生成说话口型；视频音轨按 sound-designer 阶段决定保留或静音
- 首帧：各镜已审核关键帧，作为 image-to-video 的第一帧
- 状态：S001 已试跑通过（视频路径 `clips/Subtle_2_5D_animation_from_the_2026-11-28T03-57-06.mp4`，模型 4.46 秒、取用 0–3 秒）；当前按用户选择 1 扩展 S002–S005
- 工具能力：VideoGen 要求 `seconds` 为 4–15；S001–S010 等 3 秒镜头按“生成 4 秒再截取 0–3 秒”处理。实测输出 768×1152、24fps、带 AAC 音轨，aspect_ratio=9:16 生效
- 审核：已抽帧查看首/中/末帧，角色一致、线轮与线连续、有细微后仰/瞪眼动作、无变形闪烁；属“绷线僵住”镜头，小幅动作合适

---

## S001（0–3 秒，双人中近景，固定机位）

**首帧**：`images/Vertical_9_16_animation_keyfra_2026-11-28T03-22-33.png`
**起始状态**：A 左 B 右，猫前爪按住木质线轮、双耳后压，鹦鹉双脚踩住线尾、冠羽竖起，线松弛。
**主要动作**：风筝线在半秒内猛地绷直（线由松变紧的 Snap）；猫身体一沉、后腿向后蹭半步、耳朵压得更低，前爪把线轮按得更紧；鹦鹉脚趾扣紧线尾、头往后一仰、冠羽晃两下。
**结果**：两人都被拽得后倾半寸后僵住，定格约 0.3 秒。
**表情变化**：猫从警觉→瞪大眼惊吓；鹦鹉从得意→眼睛睁圆、冠羽由竖起变乱。
**运镜**：固定机位不推拉，轴线左→右不变，树在画面右侧。
**无对白约束**：猫可张嘴做无声惊呼，鹦鹉喙闭合或微张，不生成说话口型。
**英文提示词（用于生成）**：Subtle 2.5D animation from the given first frame, warm 3D cartoon style. The kite line suddenly snaps taut; the fluffy calico cat in red sweater braces, presses the spool firmer with both front paws, ears flatten, hind paws scoot back half a step, eyes widen. The colorful parrot grips the line tail with both feet, tilts its head back, crest feathers wobble. Both freeze leaning back for a beat. Fixed camera, no zoom, axis left-to-right, tree at right. No dialogue, no lip-sync, no text. Preserve character designs exactly, no morphing, no extra limbs, no flicker.

## S002（3–6 秒，心太软表情特写，轻推近）

**首帧**：`images/Vertical_9_16_animation_keyfra_2026-11-28T03-23-05.png`
**起始状态**：猫四足站稳，双前爪按住线轮，耳朵后压，线向右上轻拉。
**主要动作**：猫后腿慢慢退半步、脚跟陷进草里，前爪微微发抖但不敢用力，耳朵一颤一颤，眼睛眯起又睁开。
**结果**：线轮仍被按住，猫身体保持低姿态、前爪发抖定格。
**表情变化**：担忧→咬牙忍住→更担忧，眼神不敢用力。
**运镜**：固定机位轻推近到猫脸，不跨轴。
**无对白约束**：可无声抿嘴，不生成说话口型。
**英文提示词（用于生成）**：Subtle 2.5D animation from the given first frame, warm fluffy 3D cartoon style. The fluffy calico cat in red sweater slowly steps one hind paw backward into the grass, front paws tremble slightly while still pressing the spool, ears twitch, eyes narrow with worry then open wide again. Gentle slow push-in toward the cat's face, fixed axis. No dialogue, no lip-sync, no text. Preserve character design, no morphing, no extra limbs, no flicker.

## S003（6–9 秒，刚子前景与风筝，固定机位）

**首帧**：`images/Vertical_9_16_animation_keyfra_2026-11-28T03-19-02.png`
**起始状态**：鹦鹉在前景右侧站立、昂头看风筝，冠羽竖起，线尾在脚边。
**主要动作**：一只脚悄悄伸出、脚趾扣住线轮，喙低头叼起线尾，头再昂起、胸挺，冠羽得意地抖一下。
**结果**：脚趾扣紧线轮、喙叼线尾，昂头站定，定格约半秒。
**表情变化**：装作若无其事→得意扬眉。
**运镜**：固定机位，鹦鹉前景、风筝在右上远景，不推拉。
**无对白约束**：喙叼线不说话，不生成说话口型。
**英文提示词（用于生成）**：Subtle 2.5D animation from the given first frame, warm 3D cartoon style. The colorful green-and-red parrot secretly hooks the kite spool with one foot, lowers its yellow hooked beak to grab the line tail, then lifts its head proudly and puffs its chest, crest feather bouncing once. Fixed camera, parrot in foreground, small kite in upper-right distance. No dialogue, no lip-sync, no text. Wings stay folded against body, no hands, preserve character design, no morphing, no flicker.

## S004（9–12 秒，双人中近景，固定机位）

**首帧**：`images/Vertical_9_16_animation_keyfra_2026-11-28T03-29-04.png`
**起始状态**：A 左 B 右相距一个身位，猫蹲低护轮、前爪按轮，鹦鹉一脚伸向线轮，两人视线都在轮上。
**主要动作**：猫耳朵转向鹦鹉、前爪想按住轮子；鹦鹉脚趾快速一扣，把线轮从猫爪下钩走并抬起脚；猫扑空半步、爪落空。
**结果**：线轮转到鹦鹉脚趾上，猫扑空、大眼瞪圆，鹦鹉昂头得意。
**表情变化**：猫专注→惊讶落空；鹦鹉暗得意→昂头炫耀。
**运镜**：固定机位，轴线左→右不变。
**无对白约束**：无口型说话。
**英文提示词**：Subtle 2.5D animation from the given first frame, warm 3D cartoon style. The fluffy calico cat in red sweater turns its ears toward the parrot and reaches a front paw to hold the spool, but the colorful green-and-red parrot quickly hooks the wooden spool away with one foot and lifts it; the cat lunges half a step and misses, eyes wide. The parrot lifts its head proudly. Fixed camera, axis left-to-right. No dialogue, no lip-sync, no text. Wings stay folded, no hands, preserve designs, no morphing, no flicker.

## S005（12–15 秒，刚子表情特写，固定机位）

**首帧**：`images/Vertical_9_16_animation_keyfra_2026-11-28T03-29-35.png`
**起始状态**：鹦鹉右脚趾间卡着线轮、昂头得意，线开始绕脚。
**主要动作**：鹦鹉另一只脚蹬地想扑飞，却原地打转半圈；线轮卡在脚趾间跟着转、线越绕越紧；冠羽由竖起倒伏，眼睛瞪圆。
**结果**：扑飞失败、原地乱蹦，线轮仍卡脚，神情由得意转慌张。
**表情变化**：得意→慌张瞪眼、冠羽乱。
**运镜**：固定机位，对准脚趾与线轮。
**无对白约束**：可无声惊呼，不生成说话口型。
**英文提示词**：Subtle 2.5D animation from the given first frame, warm 3D cartoon style. Close-up of the colorful green-and-red parrot: it tries to push off the ground and flutter up, but the wooden spool stuck between its toes spins with the foot and the line wraps tighter around the foot; the parrot spins half a turn in place, its crest flattens, eyes go wide with alarm, and it hops in place failing to lift off. Fixed camera on foot and spool. No dialogue, no lip-sync, no text. Wings are feathered bird wings, NOT hands, no fingers, preserve design, no morphing, no flicker.

---

## 试跑批次执行结果（S001–S005）

| 镜号 | 结果 | 视频文件 | 说明 |
|---|---|---|---|
| S001 | 通过 | `clips/Subtle_2_5D_animation_from_the_2026-11-28T03-57-06.mp4` | 细微后仰/瞪眼，绷线僵住镜头合适；取 0–3 秒 |
| S002 | 通过 | `clips/Subtle_2_5D_animation_from_the_2026-11-28T04-01-24.mp4` | 猫四足按轮、担忧表情、轻推近；取 0–3 秒 |
| S003 | 未通过（作废 2 次） | `clips/S003-rejected-wing-hand.mp4`、`clips/S003-rejected-hand-v2.mp4` | 图生视频把鹦鹉翅膀重绘成"手"握线轮，两次均违反"翅膀不持物" |
| S004 | 通过 | `clips/Subtle_2_5D_animation_from_the_2026-11-28T04-05-51.mp4` | 猫扑空、鹦鹉脚钩轮、轴线正确；取 0–3 秒 |
| S005 | 未通过（作废 1 次） | `clips/S005-rejected-hand-spool.mp4` | 线轮被生成的"手"握住而非卡在脚趾间，且有运动模糊 |

- 工具实测：VideoGen 输出 768×1152 / 24fps / 4.46 秒 / 带 AAC 音轨；`seconds` 下限 4，故 3 秒镜头取 0–3 秒。
- **阻塞**：生成 S003 重做版时 VideoGen 返回 HTTP 429（code 14018）“额度已用尽”，需购买加量包后继续。所有视频生成调用已停止，不再重试。
- 失败镜头重做策略：S003/S005 改用**纯文字生成**（不绑定含线轮的首帧），并在提示词最前声明“鹦鹉只有两只鸟脚和喙、翅膀贴身、无手无手指”，从源头避免首帧重绘引入手。
- 当前状态：S001/S002/S004 的 `image_status` 与 `video_status` 均 approved、`status=approved`；S003/S005/S006–S020 的 `video_status` 仍 pending。未做剪辑成片，未生成音频。

---

## S006–S020 动作提示词（待额度恢复后提交）

统一前缀：`Warm rounded 3D cartoon animation, subtle motion, from the given first frame, fixed camera, no dialogue, no lip-sync, no text, preserve exact character designs, no morphing, no flicker.` 统一尾部约束：`cat stays a real quadrupedal cat on four legs, never upright, no human arms; the parrot has ONLY two bird feet and a beak, wings are flat feathered wings and never hold anything, no hands, no fingers.`

### S006（15–18 秒，追逐全景，固定机位）
**起始状态**：A 左 B 右，线轮在 B 脚上，线在两人之间。
**动作**：鹦鹉原地乱蹦、线越绕越紧；猫上前一步想帮忙，被绷紧的线牵住后腿、向后拽回半步。
**结果**：两人同时僵住，猫耳朵前竖，鹦鹉冠羽乱。
**运镜**：固定全景，右侧保留树，轴线不跨。
**英文**：`... the parrot hops in place with the kite line tangled around its foot while the fluffy calico cat steps forward to help and is pulled back half a step by the taut line; both characters freeze. Fixed wide shot, tree at right, axis left-to-right.`

### S007（18–21 秒，猫特写，轻推近）
**起始状态**：猫蹲低伸爪，线轮在画面右缘 B 脚上。
**动作**：猫前爪伸出够线轮，爪尖打滑只擦过边缘，爪收回；猫低头看自己的爪尖。
**结果**：线轮没动，猫爪悬空后缩回。
**运镜**：固定机位轻推近，不跨轴。
**英文**：`... close-up of the fluffy calico cat reaching one front paw toward the wooden spool just off frame; the paw pads slip and only brush the edge, then withdraw; the cat lowers its head and looks at its own slipping paw. Gentle push-in, no parrot visible in frame.`

### S008（21–24 秒，鹦鹉特写）
**起始状态**：鹦鹉在右，线轮卡脚，斜看向左边的猫。
**动作**：鹦鹉斜眼瞥一下，转回头昂起下巴挺起胸，翅膀微微张开但空手，脚下扣得更紧。
**结果**：昂头站定，冠羽竖直，线轮仍卡脚。
**运镜**：固定机位对准侧脸与卡脚的线轮。
**英文**：`... the colorful parrot glances sideways toward the cat off frame, lifts its chin, puffs its chest and lifts its wings slightly WITHOUT holding anything, one foot clamping the wooden spool tighter. Fixed close-up on face and foot.`

### S009（24–27 秒，猫特写）
**起始状态**：猫在左侧身向右，前爪收在胸前，线尾垂在面前。
**动作**：猫低头、嘴张开轻咬线尾想帮忙解开，胡须被线缠到，眼睛专注。
**结果**：猫头低、胡须贴着线，线尾搭在下颌。
**运镜**：固定机位对准侧脸。
**英文**：`... the fluffy calico cat lowers its head and gently bites the loose kite line with its mouth to help, the line brushing its long whiskers, eyes focused and worried. Fixed close-up on the cat's side profile.`

### S010（27–30 秒，鹦鹉前景）
**起始状态**：鹦鹉在右侧，双脚踩地，线尾在脚边，盯着线头。
**动作**：鹦鹉扑飞向上够线头，翅膀扑开；落下时蓝色长尾羽扫进地面的线团，尾羽被缠住，身体踉跄。
**结果**：鹦鹉落地、尾羽压在线团上，神情由专注转惊愕。
**运镜**：固定机位，前景鹦鹉、地面线团。
**英文**：`... the colorful parrot flutters up to grab the line end with its beak, then lands awkwardly as its long BLUE tail feather sweeps into the loose ball of kite line on the ground and gets tangled; crest messy, eyes wide. Fixed camera.`

### S011（30–34 秒，追逐全景，右侧树根）
**起始状态**：A 左 B 右，线团居中。
**动作**：线团滚动，缠住猫的胡须与前爪、缠进鹦鹉蓝尾羽；两人连成一团侧滚向右侧树根。
**结果**：两人在树根前停住，晕乎乎对视，胡须与尾羽都缠着线。
**运镜**：固定全景，树根在右，轴线不跨。
**英文**：`... a rolling ball of kite line wraps around the fluffy cat's whiskers and front paws and into the parrot's blue tail feather; the two tumble together sideways as one tangled bundle and stop at the tree root on the right, dizzy. Fixed wide shot, axis left-to-right.`

### S012（34–38 秒，仰拍）
**起始状态**：两人在树根前，低头看线团。
**动作**：两人同时仰头，风筝挂在树杈上，风筝布被风抖动，线垂到树根附近。
**结果**：两人仰头盯住树杈上的风筝，眼神转出希望。
**运镜**：低机位仰拍，树在右，风筝在上方。
**英文**：`... low angle upward shot; the cat and parrot at the bottom lift their heads together and look up at a colorful kite stuck in the tree branches above, the kite fabric fluttering, the line dangling down near them. Fixed low angle, tree at right.`

### S013（38–42 秒，双人中近景）
**起始状态**：两人在树根前并排，都看树杈，线垂在面前。
**动作**：猫在左蹲下蓄力、后腿收拢；鹦鹉在右双脚踩稳、盯住线尾，喙微张；两人交换一个眼神。
**结果**：A 蹲伏蓄力、B 脚踩稳，分工就绪，定格约 0.5 秒。
**运镜**：固定机位，保留树根与垂线位置。
**英文**：`... the fluffy calico cat crouches and coils on the left, gathering for a jump, while the colorful parrot plants both feet firmly on the right and eyes the dangling line; they exchange a quick glance. Fixed two-character medium shot, line hanging between them.`

### S014（42–46 秒，仰拍树杈）
**起始状态**：A 左 B 右，风筝在右上树杈，线垂下。
**动作**：猫四足腾空水平扑跳，前爪伸向垂线；鹦鹉双脚抓稳树根、喙拉住线，翅膀收拢。
**结果**：猫跃到最高点、爪接近线，风筝晃了一下。
**运镜**：低机位仰拍树杈。
**英文**：`... low angle upward shot; the fluffy calico cat leaps up HORIZONTALLY on all four legs, body stretched flat belly-down, front paws reaching for the dangling kite line, while the parrot grips the tree root with both feet and holds the line in its beak, wings folded flat.`

### S015（46–50 秒，猫特写仰拍，轻推）
**起始状态**：猫在左下地面，尾线晃到头顶。
**动作**：猫蹲下再跳，腾空时身体水平、四肢收拢，爪尖擦过尾线但没抓住；风筝向下晃一截。
**结果**：猫在空中最高点，眼睛亮起，尾线从爪尖滑过。
**运镜**：低机位轻推近。
**英文**：`... the fluffy calico cat crouches and leaps again, body stretched horizontally in mid-air with legs tucked, its paw pads just brushing the kite tail ribbon without catching it; the kite dips slightly lower, eyes bright with hope. Low angle with gentle push-in.`

### S016（50–54 秒，鹦鹉特写）
**起始状态**：鹦鹉在树根右侧，喙向后拉线，蓝尾羽贴近线。
**动作**：鹦鹉扑飞时线绕过自己蓝尾羽，越缠越紧，把自己绑在树枝上；冠羽倒伏，翅膀半张被绷住。
**结果**：鹦鹉绕树枝半圈、尾羽与线打结，神情错愕。
**运镜**：固定机位，对准喙、脚与长蓝尾羽。
**英文**：`... the colorful parrot pulls the line with its beak but the line loops around its OWN long blue tail feather and tightens as it flutters, tying itself to the branch; crest flattens, wings half-open and held taut. Fixed close-up on beak, feet and blue tail.`

### S017（54–59 秒，仰拍，前景两人背景风筝）
**起始状态**：A 在左下落地，B 缠在右侧树枝，线轮仍在 B 脚边。
**动作**：线猛地回弹，木质线轮从 B 脚上弹起，飞到树杈处正好套住风筝；风筝开始上升。
**结果**：两人僵住仰望，风筝带着线轮向上。
**运镜**：低机位仰拍，前景两人、背景树杈风筝。
**英文**：`... the line snaps back and the wooden spool springs up from the parrot's foot, flying up to the branch and landing right around the kite so the kite begins to rise; both characters freeze and stare up. Low angle, kite in background.`

### S018（59–65 秒，追逐全景，轻拉远）
**起始状态**：A 在左下地面，B 在右侧树枝，风筝刚开始上升。
**动作**：风筝带线轮升空，把猫的前爪与鹦鹉的尾羽一起拽离地面；两人悬在半空向右上移动，大眼对视。
**结果**：两人都离开地面被拖着飞，胡须与尾羽连着线。
**运镜**：固定全景后轻拉远，保留树与拉起方向。
**英文**：`... the kite with the spool attached rises and lifts BOTH characters off the ground — the fluffy cat by its front paws and the parrot by its tail feather — they hang suspended in mid-air drifting up-right with wide eyes. Fixed wide shot with slight pull-back.`

### S019（65–68 秒，悬空特写）
**起始状态**：A 左 B 右悬空，互相对视，线连着上方。
**动作**：猫蜷缩着用前爪护住鹦鹉，胡须缠线；鹦鹉冠羽倒伏、尾羽还绑着线；两人一起看向右上。
**结果**：身体同时一僵、飘移停顿，眼神转向右上。
**运镜**：固定机位，天空为背景。
**英文**：`... the two characters hang suspended side by side in the sky; the fluffy calico cat curls up and shields the parrot with its front paws, whiskers tangled in the line, the parrot's crest flattened and tail feather still tied; both freeze and look up to the right. Fixed medium shot, sky background.`

### S020（68–70 秒，反打，鸟群钩子）
**起始状态**：两人在左下悬空，鸟群在右上远处。
**动作**：一只深灰大鸟俯冲下来，喙叼住风筝线，朝鸟群方向飞走，线绷直把两人拖向画面右上、拖出画面。
**结果**：两人瞪大眼被拖走，方向改变。
**运镜**：固定机位，反打到树梢上方。
**英文**：`... a LARGE dark charcoal-grey wild bird swoops in, catches the kite line in its beak and flies off toward the flock in the upper right, dragging the two characters out of frame to the upper right; a flock of small ordinary birds above. Exactly ONE green parrot in the image. Fixed wide reverse shot.`

---

## 音效与剪辑产出（额度阻塞期间完成）

**音效素材（真实文件，16 个 + BGM）**
- 本地 FFmpeg 合成：`line-taut`（线绷紧）、`line-winding`（绕线呼呼）、`paw-grass`（爪垫摩擦）、`thud-root`（撞树根）、`wing-flutter`（翅膀扑腾）、`kite-flap`（风筝布抖）、`rising-wind`（升空风声）、`flock-wings`（群鸟振翅）、`meow-cat`（猫叫）、`gasp`（吸气）、`ambience-field`（草地底噪 70s）
- macOS 系统音效（/System/Library/Sounds）：`Tink.aiff`→惊讶叮声、`Glass.aiff`→咔哒、`Ping.aiff`→线轮弹跳、`Frog.aiff`→变调上扬作鹦鹉尖叫
- BGM：`audio/bgm-xiaokuan.wav`，70.06 秒，四音木琴式正弦 + 回声，轻快风格，结尾 4 秒渐出

**音频时间轴**：`audio.json`，33 条 cue（31 音效 + BGM/环境底噪），覆盖全部 20 镜；已用 silencedetect 验证落位与设计时间一致（如 1.36 / 5.42 / 7.43 / 10.13 / 33.21 / 68.2 秒），无超界。

**混音**：`python3 build_mix.py` → `audio/mix-preview.wav`，70.000 秒，均值 -35.8dB、峰值 -7.5dB、Flat factor 0（无削波）。视频自带模型环境音统一静音（`mix_policy.source_audio=mute`），避免与音效叠加掩盖。

**剪辑**：`python3 build_final.py [--preview]` → `final.mp4` / `final-preview.mp4`
- 参数：1080×1920 / 30fps / MP4 H.264 (crf 20) + AAC 192k / 44.1kHz
- 缩放方案：关键帧为 1024×1536 (2:3)，成片 9:16，用 `scale=increase` 等比填满后左右各裁 7.8%（角色居中，实测双人镜头 S014 两人与风筝均完整，未切到主体）；不拉伸角色
- 拼接：按 shots.json 的 source_in/source_out 逐镜截取，硬切 0 秒，不做淡入淡出重叠，总长不漂移
- 验收：`final-preview.mp4` 元数据 1080×1920/30fps/70.000 秒，blackdetect 未发现黑帧，抽帧确认画面与角色完整

**当前状态**：最终成片仍未完成——S003/S005 及 S006–S020 的镜头动画待视频额度恢复后补齐；`final-preview.mp4` 是 3 镜动画 + 17 镜静态关键帧的进度样片，不是成片。
