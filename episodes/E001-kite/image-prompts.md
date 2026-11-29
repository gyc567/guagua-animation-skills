# 关键帧提示词与生成记录（draft-v4 / 历史记录为 draft-v3）

> ⚠️ **draft-v4 形象更新（2026-11-29）**：胖橘由"三花猫+红毛衣"改为**橘色虎斑猫**，翠翠由"彩色鹦鹉"改为**灰色非洲灰鹦鹉（红色短尾羽）**。基于 draft-v3 形象的 **20 张已审核关键帧全部作废待重做**（留存对照），`image_status` 全部回到 pending。下方 S001–S020 的提示词与审核记录保留为 draft-v3 历史档案；重新生成时须以 v4 参考图与本文"角色版本与道具约定（draft-v4）"为准，缠线机关由"蓝长尾羽"改为"翅膀根"。

- 日期：2026-11-28（draft-v3 生成）；2026-11-29（draft-v4 形象更新）
- 角色版本：`draft-v4`（胖橘 = 橘色虎斑猫；翠翠 = 灰色非洲灰鹦鹉，红色短尾羽）
- 生成工具：ImageGen（图像生成单独计费，每张约 5–10 积分）
- draft-v3 重做新生成 **3 张**（1 张猫参考图 + S001/S002 重做），约 15–30 积分；扩展 S004–S008 新增 **5 张**，约 25–50 积分；扩展 S009–S013 新增 **6 张**（5 张 + S011 直立作废重做 1 张），约 30–60 积分；扩展 S014–S020 新增 **13 张**（7 张首版 + 6 张重做），约 65–130 积分；累计本次会话约 **34 张**，约 170–340 积分
- 本次**未生成视频或音频**
- 参数：参考图 `1024x1024` / quality high；关键帧 `1024x1536`（竖向，成片阶段再统一到 9:16）/ quality high / `input_fidelity=high` / `revise=false`

## 参考图（真实文件）

当前版本（draft-v4，待审核定稿）：

| 角色 | 参考图路径 | 说明 |
|---|---|---|
| 胖橘（A，draft-v4） | `reference-images/cat-pangju-v4-ref.jpg` | 用户提供：橘色虎斑猫四视图（正/侧/背），奶白口鼻/胸口/肚皮/爪尖、粉鼻、琥珀色大圆眼、白胡须；图中直立站姿仅为设定展示，正片保持四足 |
| 翠翠（B，draft-v4） | `reference-images/parrot-cuicui-v4-ref.jpg` | 用户提供：灰色非洲灰鹦鹉四视图，灰色鳞片状羽毛、浅灰白面部、深灰弯喙、红色短尾羽、头顶小撮短羽 |
| 场景：客厅 | `reference-images/scene-living-room-ref.jpg` | 暖调客厅：橘色沙发、猫爬架、毛线球、水晶吊灯，暖色日光 |
| 场景：小镇街道 | `reference-images/scene-village-street-ref.jpg` | 皮克斯风小镇街道：面包房、路灯、石板路，暖色日光 |

历史/作废留存（均未采用为当前版本）：
- `reference-images/cat-pangju-ref.webp`：draft-v3 猫参考图（三花猫+红毛衣），被 draft-v4 取代。
- `reference-images/parrot-cuicui-ref.webp`：draft-v2/v3 鹦鹉参考图（绿身红橙腹、蓝长尾、冠羽），被 draft-v4 取代。
- `rejected/cat-reference-rejected-bipedal.webp`：draft-v2 第一版猫参考图，直立人形姿态，作废。
- `rejected/cat-ref-v2-superseded.webp`：draft-v2 黄色猫参考图，被 draft-v3 取代。
- `rejected/S001-rejected-wing-hand.webp`：S001 第一版鹦鹉翅膀出现"手"，作废。
- `rejected/S001-v2-superseded.webp`、`rejected/S002-v2-superseded.webp`：draft-v2 关键帧，被 draft-v3 取代。
- `rejected/S011-rejected-upright-cat.webp`：S011 第一版猫呈直立坐姿、前爪抬起像手，违反四足设定，作废。
- `rejected/S014-rejected-upright-cat.webp`、`rejected/S014-rejected-wing-hand-v2.webp`：S014 首版猫直立且鹦鹉翅膀出手、二版猫仍偏直立，均作废。
- `rejected/S015-rejected-upright-cat.webp`：S015 首版猫直立跳跃、前爪像手，作废。
- `rejected/S018-rejected-upright-cat.webp`、`rejected/S019-rejected-upright-cat.webp`：S018/S019 首版猫在空中直立、前爪像手，作废。
- `rejected/S020-rejected-upright-cat-and-extra-parrot.webp`：S020 首版猫直立且画面多出一只同款绿鹦鹉充当"大鸟"，作废。
- `rejected/S014-accepted-circular-crop.webp`：S014 动作合格但被生成成圆形裁切，未采用为最终版。

## 角色版本与道具约定（draft-v4）

- 胖橘：毛茸茸橘色虎斑猫（奶白口鼻/肚皮/爪尖、粉鼻、琥珀色大圆眼、白胡须），四足着地，前爪按/抱线轮，嘴可叼线尾；不直立、不打结、不穿衣物。
- 翠翠：灰色非洲灰鹦鹉（红色短尾羽、深灰弯喙、头顶小撮短羽），双脚抓握、喙叼线尾；翅膀只做扑飞与平衡，不持物、不叉腰；短距扑飞约两三个身位；无长尾羽，缠线机关一律用翅膀根。
- 统一英文描述：猫 = `chubby orange tabby cat with cream-white muzzle, belly and paw tips, pink nose, big amber eyes, white whiskers`；鹦鹉 = `grey African grey parrot with scalloped grey feathers, pale face, dark grey hooked beak, short bright-red tail, small crown feather tuft`。
- 镜头轴线：自左向右，A 在左、B 在右，树在画面右侧，风筝线向右上。

## 以下为 draft-v3 历史生成记录（素材已随 v4 作废，仅存档对照）

---

## S001（0–3 秒，双人中近景，draft-v3 重做）

**提示词**：Vertical 9:16 animation keyframe, shot S001, character version draft-v3. Use the attached sheets as definitive designs. Warm rounded 3D cartoon, extremely soft fluffy fur, plush-toy charm, bright warm daylight on an open grassy field. On the LEFT: a fluffy calico cat with orange and gray-black patches, big emerald-green eyes, pink nose, white fluffy muzzle and long whiskers, wearing a red knitted turtleneck sweater, standing on all four legs and pressing a wooden kite spool down with both front paws, ears flattened, eyes wide with surprise. On the RIGHT: a colorful green-and-red parrot with long blue tail feathers and upright crest. CRITICAL for the parrot: ONLY two feet and a beak; wings folded flat against the body like real bird wings; NO hands, NO fingers, NO claw or hand emerging from the wing; the parrot holds the kite line ONLY in its yellow hooked beak while both feet remain on the grass. The kite line snaps taut toward the upper right; both characters freeze in surprise. Tree trunk at far right edge. Two-character medium shot, no text.

**输入参考图**：draft-v3 猫参考图 + 鹦鹉参考图
**输出**：`images/Vertical_9_16_animation_keyfra_2026-11-28T03-22-33.png`
**审核**：通过。猫毛茸茸三花、绿眼红毛衣、四足按轮；鹦鹉双脚着地、翅膀收拢、仅用喙叼线；树在右，双人中近景。`image_status=approved`，`video_status=pending`。

## S002（3–6 秒，胖橘表情特写，draft-v3 重做）

**提示词**：Vertical 9:16 animation keyframe, shot S002, character version draft-v3. Use the attached sheets as definitive designs; this shot features ONLY the fluffy calico cat. Warm rounded 3D cartoon, extremely soft fluffy fur, plush-toy charm, bright warm daylight, grassy field. Close-up of a chubby calico cat with orange and gray-black patches, big emerald-green eyes, pink nose, white fluffy muzzle, long whiskers and a red knitted turtleneck sweater, standing on all four legs, carefully pressing a wooden kite spool with both front paws, ears pressed back, eyes narrowed with worry, hind legs stepping half a step backward, claws not extended. The kite line pulls gently to the upper right. Shallow depth of field, expressive cute face, no other characters in frame, no text.

**输入参考图**：draft-v3 猫参考图 + 鹦鹉参考图（仅风格锚定）
**输出**：`images/Vertical_9_16_animation_keyfra_2026-11-28T03-23-05.png`
**审核**：通过。只有猫，毛茸茸三花特征与红毛衣一致，四足按轮、担忧表情、线向右上。`image_status=approved`，`video_status=pending`。

## S003（6–9 秒，翠翠前景与风筝，沿用 draft-v2 成图）

**提示词**：Vertical 9:16 animation keyframe, shot S003. Use the two attached character sheets as definitive designs; this shot features ONLY the colorful parrot with emerald green body, red-orange chest, long blue tail feathers, yellow hooked beak and upright crest. Warm rounded 3D cartoon, soft matte material, bright warm daylight, grassy field. Foreground medium shot of the parrot standing on two zygodactyl feet, one foot secretly hooking the kite spool, yellow beak holding the kite line tail, head lifted with proud expression, crest erect, wings folded at sides (wings are not hands). In the upper-right background a small colorful kite floats in the sky, kite line stretching down to the parrot. Shallow depth of field, no cat in frame, no text.

**输出**：`images/Vertical_9_16_animation_keyfra_2026-11-28T03-19-02.png`
**沿用说明**：本镜没有猫，鹦鹉设计未变，故不重做以避免无谓消耗；视觉审核仍为通过。`image_status=approved`，`video_status=pending`。

---

## S004–S008（扩展批次，draft-v3）

统一输入：draft-v3 猫参考图 + 鹦鹉参考图；参数同上（`1024x1536` / high / `input_fidelity=high`）。统一风格锚点：暖色日光草地、树在右、猫四足且穿红毛衣、鹦鹉只有双脚与喙、翅膀不持物。

| 镜号 | 输出文件 | 动作要点 | 审核 |
|---|---|---|---|
| S004 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-29-04.png` | 双人中近景：猫伸爪想阻止，鹦鹉一脚钩走线轮；线轮位于猫爪与鹦鹉脚之间，交接瞬间略含糊但可读 | 通过 |
| S005 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-29-35.png` | 鹦鹉特写：线轮卡在脚趾间、线绕脚、表情慌张、冠羽略乱 | 通过 |
| S006 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-30-05.png` | 全景：猫上前帮忙被线牵回半步，鹦鹉原地乱蹦，两人僵住 | 通过 |
| S007 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-30-40.png` | 猫特写：前爪去够线轮、爪尖打滑只碰到边缘，担忧表情 | 通过 |
| S008 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-31-10.png` | 鹦鹉特写：斜眼、昂头挺胸逞强，一脚夹紧线轮；翅膀略张但不持物 | 通过 |

提示词摘要（完整英文提示词与请求参数保留在生成记录中）：
- S004：`shot S004 ... fluffy calico cat on left reaching toward spool, parrot on right hooking spool with one foot, wings folded flat, no hands, cat never stands upright`
- S005：`shot S005 ... spool stuck between parrot toes, line winding around foot, crest flattened, wings folded, no hands/fingers`
- S006：`shot S006 ... wide chase shot, cat on left stepping forward but pulled back, parrot on right hopping with tangled line, axis left-to-right`
- S007：`shot S007 ... only cat on four legs, one front paw slipping on spool edge, worried eyes, no parrot`
- S008：`shot S008 ... only parrot glancing sideways, proud pose, one foot clamping spool, wings not holding anything`

五镜均为 `image_status=approved`；`status` 与 `video_status` 保持 `pending`。

## S009–S013（扩展批次，draft-v3）

统一输入：draft-v3 猫参考图 + 鹦鹉参考图；参数同上（`1024x1536` / high / `input_fidelity=high`）。统一风格锚点：暖色日光草地、树在右侧、猫四足且穿红毛衣、鹦鹉只有双脚与喙、翅膀不持物。

| 镜号 | 输出文件 | 动作要点 | 审核 |
|---|---|---|---|
| S009 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-34-22.png` | 猫特写：四足站立低头，嘴轻咬线帮解围，胡须贴线，眼神担忧专注 | 通过 |
| S010 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-34-52.png` | 鹦鹉特写：扑飞抢线头、翅膀乱扇，蓝色长尾羽扫进线团，冠羽乱、神情由得意转慌 | 通过 |
| S011 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-37-09.png` | 全景：线团缠住猫胡须前爪与鹦鹉蓝尾羽，两人连成一团滚向右侧树根；第一版猫直立作废，重做版猫侧躺/蹲伏、四足收拢 | 重做后通过 |
| S012 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-35-50.png` | 低机位仰拍：风筝挂在右侧树杈、线垂下，两人同时仰头、表情转希望 | 通过 |
| S013 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-36-16.png` | 双人中近景：树根下分工，猫蹲伏蓄力、鹦鹉双脚踩稳盯线尾，垂线在两人之间 | 通过 |

提示词摘要（完整英文提示词与请求参数保留在生成记录中）：
- S009：`shot S009 ... only cat on four legs, lowering head to gently bite kite line, whiskers touching line, worried eyes, no parrot`
- S010：`shot S010 ... only parrot fluttering down, wings flapping, long BLUE tail feather sweeping into ball of line, no hands/fingers`
- S011：`shot S011 revised ... cat lying on its SIDE while tumbling, body horizontal, NEVER sitting upright, parrot tangled in line rolling toward tree root`
- S012：`shot S012 ... LOW ANGLE UPWARD SHOT, kite caught in tree branches high above, cat and parrot tilting heads up hopefully`
- S013：`shot S013 ... tree root scene, cat crouching to jump on left, parrot planting feet on right, line hanging between them, splitting tasks`

五镜均为 `image_status=approved`；`status` 与 `video_status` 保持 `pending`。

## S014–S020（最终批次，draft-v3）

统一输入：draft-v3 猫参考图 + 鹦鹉参考图；参数同上（`1024x1536` / high / `input_fidelity=high`）。统一风格锚点：暖色日光、树在右侧、猫四足且穿红毛衣、鹦鹉只有双脚与喙、翅膀不持物。本批发现图像工具在"猫腾空/扑跳"场景极易把猫生成直立人形，故重做版将"猫身体水平轴、肚皮朝下、四肢收拢、绝不直立"与"鹦鹉翅膀不是手、线只经喙"两条禁忌提到提示词最前，并要求全幅矩形（避免圆形裁切）。

| 镜号 | 输出文件 | 动作要点 | 审核 |
|---|---|---|---|
| S014 | `images/S014-approved.png` | 仰拍：猫水平扑跳够线，鹦鹉双脚抓树根、喙叼线；首版与二版作废，最终版全幅、猫横向 | 重做后通过（前爪略像手，动作可读） |
| S015 | `images/S015-approved.png` | 猫特写短跳：爪尖擦过风筝飘带未抓住，身体倾斜横向；首版直立作废 | 重做后通过（前爪略像手） |
| S016 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-41-30.png` | 鹦鹉特写：线绕自己蓝尾羽并绑在树枝上，冠羽倒伏、神情错愕；翅膀为羽毛翅 | 通过（地面偏沙色，属场景小瑕疵） |
| S017 | `images/Vertical_9_16_animation_keyfra_2026-11-28T03-42-01.png` | 线轮弹起套在风筝上、风筝开始上升，猫四足惊讶仰望，鹦鹉缠在树枝 | 通过 |
| S018 | `images/S018-approved.png` | 风筝带线轮升空，两人被拽离地面升向右上，猫蜷缩四足收拢；首版直立作废 | 重做后通过 |
| S019 | `images/S019-approved.png` | 两人悬空对视后一同看向右上，猫蜷缩护着鹦鹉；首版直立作废 | 重做后通过 |
| S020 | `images/S020-approved.png` | 结尾钩子：深灰大鸟叼线与鸟群在右上，拖走两人；首版猫直立且多一只同款鹦鹉，作废 | 重做后通过 |

提示词摘要（完整英文提示词与请求参数保留在生成记录中）：
- S014：`shot S014 FINAL ... two absolute anatomy rules ... cat leaps horizontally belly-down, parrot holds line only in beak, wings folded flat, full-frame rectangular`
- S015：`shot S015 FINAL ... cat body stretched flat, all four legs trailing, never upright, paw pads brushing kite ribbon, full-frame`
- S016：`shot S016 ... line looped around parrot's OWN blue tail feather, tied to tree branch, crest flattened, no hands`
- S017：`shot S017 ... wooden spool looped onto the kite, kite begins to rise, cat on four legs, parrot tangled on branch`
- S018：`shot S018 FINAL ... kite with spool lifting both characters, cat curled horizontally, four legs tucked, full-frame`
- S019：`shot S019 FINAL ... two characters suspended side by side, cat curled horizontally nestling parrot, glance upper right, full-frame`
- S020：`shot S020 FINAL ... EXACTLY ONE green parrot, large dark charcoal-gray wild bird catching line with flock, cat curled, full-frame`

七镜均为 `image_status=approved`；`status` 与 `video_status` 保持 `pending`。

## 连续性与交接

- 二十镜同属《放风筝》单集，暖色日光一致；主场景从草地（S001–S011）→ 树根（S012–S013）→ 树杈上方（S014–S017）→ 树梢天空（S018–S020）。轴线始终左→右、树在右。
- 完整因果链：线绷直 → 鹦鹉钩走线轮卡脚 → 两人拉扯 → 猫叼线帮忙 → 鹦鹉尾羽缠线团 → 两人滚到树根 → 风筝卡树杈 → 分工够风筝 → 鹦鹉把自己绑在树上 → 线轮套住风筝 → 风筝带两人升空 → 大鸟叼线拖走（下一集钩子：鸟群方向）。
- 猫腾空镜头（S014/S015/S018/S019/S020）经多次重做后达成"身体水平/蜷缩、不直立"的最低可读标准，S014/S015 前爪仍略像手，属已知残留瑕疵；若进入精细动画阶段建议重点重做这两镜。
- （draft-v3 时点）S001–S020 全部 20 镜关键帧通过视觉审核，`image_path` 均指向真实文件，`image_status=approved`；所有镜头的 `status` 与 `video_status` 仍为 `pending`。
- **draft-v4 现状（2026-11-29）**：上述 20 张关键帧形象已过期，`image_status` 全部回到 pending，待按 v4 参考图重新生成并审核；重做时 S010/S011/S016/S018 的缠线机关按"翅膀根"新设计执行。
- 下一步：按 v4 形象重新生成 20 镜关键帧并逐镜审核；需图像/视频生成工具与预算授权。
