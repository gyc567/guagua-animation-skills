#!/usr/bin/env python3
"""批量生成 E002 镜头动画：关键帧 → Seedance 2.5 图生视频 → 下载归档。

用法:
  python3 gen_videos.py              # 生成全部缺失镜头的视频
  python3 gen_videos.py S001 S012   # 只生成指定镜头
断点续跑：已存在的 clips/S0xx.mp4 跳过；manifest 记录 thread/run id。
"""
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prompts import CAT, PARROT, WOLF  # noqa: E402

EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(
    subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip(),
    "@pippit-dev/cli/bin/pippit-tool-cli")

CLIP_DIR = os.path.join(EP, "clips")
OUT_DIR = os.path.join(EP, "xyq_output", "clips")
MANIFEST = os.path.join(EP, "clips-manifest.json")
MODEL = os.environ.get("XYQ_VIDEO_MODEL", "Seedance_2.5")
RESOLUTION = os.environ.get("XYQ_VIDEO_RES", "720p")

# 每镜的动作提示词（从 shots.json 的 action 提炼，保留角色一致性约束）
MOTION = {
    "S001": "Both characters fall from above into a thick pile of dry leaves; leaves burst outward and slowly settle; they push their heads up out of the leaves, dazed, blinking and shaking leaves off.",
    "S002": "The cat slowly spins in place on all four legs, looking left then right then left again, ears swiveling, completely lost; the parrot beside him tilts its head and ruffles its small crown feather tuft.",
    "S003": "The parrot flaps up a short distance, bumps into the low branch, its wings flapping frantically, then tumbles down and lands on its back in the leaves, legs up, dazed.",
    "S004": "Grass parts slowly; the wolf steps forward out of the shadows into the light, tongue licking its lips, lips moving in a low growl, eyes locked forward.",
    "S005": "One beat of total stillness as they lock eyes; then the cat's fur bristles and tail puffs up, the parrot's crown feathers flare, and both spring away from the camera to the right, running.",
    "S006": "Fast chase to the right: the cat sprints flat and ducks under the log, the parrot flies low over it, and the wolf slams into the gap behind them, forcing the log aside and rattling it.",
    "S007": "The cat makes a sharp turn hugging the trunk, his bushy tail sweeping across the bark; a hanging icicle shakes loose and starts falling; the wolf lunges forward behind them.",
    "S008": "A chunk of ice smashes onto the wolf's head; he spins in a dazed circle with cartoon stars in his eyes as ice shards scatter; at the left edge the cat stops running and looks back, puzzled.",
    "S009": "The two burst out of the trees; the parrot flaps up to look over the river and hovers, calling down; the cat looks up at him and understands, ears perking up.",
    "S010": "Full-speed chase to the right along the bank; the cat runs flat and low, leaves flying from under his paws; the wolf sprints right behind him, grinning, closing in.",
    "S011": "The cat slams all four claws into the leaf litter and drops his haunches into a hard emergency stop, two furrows scraped in the leaves; his body rocks forward then settles, whiskers blown forward.",
    "S012": "The wolf's paws slip on the leaves; he slides back and plunges into the river with a huge splash, only his dripping head above the water, carried downstream, still wearing a fierce expression; the parrot hovers frozen, beak open.",
    "S013": "The wolf hauls himself out of the water, shakes himself, spraying a ring of droplets; a waterweed and a leaf stuck on his head; he throws his head back and howls angrily.",
    "S014": "The parrot flutters down beside the cat and nudges him with his beak, glancing slyly upward; the cat follows his gaze up to the beehive hanging in the branches; both pause, plotting.",
    "S015": "Chase to the right toward the big tree; the cat and the parrot run and then swing into a sharp turn toward the burrow at the roots; the wolf charges straight on behind them, not slowing.",
    "S016": "The parrot skims low along the ground, darts into the burrow, then turns back and cocks one wing at the wolf in a teasing taunt; the wolf skids to a halt directly under the hanging hive and looks up, too late.",
    "S017": "The wolf crashes into the hive; the hive drops over his head like a hat; a black cloud of angry bees explodes out and swarms around his face; he freezes in shock, eyes bulging.",
    "S018": "The wolf bolts away to the left, claws over his face, the hive still stuck on his head, the swarm of bees chasing him, crashing through bushes as he flees; the forest empties behind him.",
    "S019": "Both peek out of the burrow, panting; the cat reaches up with one front paw and gently plucks the waterweed off the parrot's feathers; the parrot leans into the paw and closes his eyes.",
    "S020": "The two stand side by side on the ridge, seen from behind; the parrot's tail flicks; the cat's ears twitch; they start walking slowly toward the distant lights as the camera pulls back and up.",
}

CONSTRAINT = ("Fixed camera, no zoom, no cut, no morphing, no flicker, no extra limbs, no text. "
              "Preserve the exact character designs from the first frame. The cat stays a real quadrupedal cat on four legs, "
              "never upright, no human arms, no hands. The parrot has ONLY two bird feet and a beak, wings are flat feathered wings, "
              "NO hands, NO fingers, never holding anything with its wings. The wolf is a four-legged cartoon wolf, no hands. "
              "Subtle natural motion, warm 3D cartoon style.")


def cli(args):
    p = subprocess.run([CLI] + args, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def parse_json(text):
    raw = text.strip()
    start = raw.find("{")
    if start >= 0:
        try:
            return json.loads(raw[start:])
        except json.JSONDecodeError:
            pass
    for line in reversed(raw.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    return {}


def load_manifest():
    if os.path.exists(MANIFEST):
        with open(MANIFEST) as f:
            return json.load(f)
    return {}


def save_manifest(m):
    with open(MANIFEST, "w") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)


def submit(prompt, image_path, duration):
    args = ["generate-video", "--model", MODEL, "--task-type", "reference",
            "--prompt", prompt, "--image", image_path,
            "--duration", str(duration), "--ratio", "9:16"]
    if RESOLUTION:
        args += ["--resolution", RESOLUTION]
    rc, out, err = cli(args)
    if rc != 0:
        return None, err or out
    d = parse_json(out)
    if "thread_id" not in d:
        return None, out[:500]
    return d, None


def poll(thread_id, run_id, max_wait=120):
    dl = os.path.join(OUT_DIR, thread_id)
    os.makedirs(dl, exist_ok=True)
    for _ in range(max_wait):
        rc, out, err = cli(["query-result", "--thread-id", thread_id,
                            "--run-id", run_id, "--download-dir", dl])
        if rc != 0:
            time.sleep(10)
            continue
        d = parse_json(out)
        st = d.get("status")
        if st in ("succeeded", "completed"):
            return d
        if st in ("failed", "canceled", "interrupted", "input_required"):
            return d
        time.sleep(10)
    return {"status": "timeout"}


def find_output(d):
    for key in ("videos", "images", "outputs"):
        for item in d.get(key) or []:
            if isinstance(item, dict):
                p = item.get("output_path") or item.get("path") or item.get("local_path")
                if p and os.path.exists(p):
                    return p
    return None


def main():
    shots = sys.argv[1:] or sorted(MOTION.keys())
    os.makedirs(CLIP_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    shots_json = json.load(open(os.path.join(EP, "shots.json")))
    durations = {s["shot_id"]: s["duration_s"] for s in shots_json["shots"]}
    manifest = load_manifest()
    for shot in shots:
        dest = os.path.join(CLIP_DIR, f"{shot}.mp4")
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            print(f"[skip] {shot} 已存在", flush=True)
            continue
        kf = os.path.join(EP, "keyframes", f"{shot}.png")
        if not os.path.exists(kf):
            print(f"[MISS-KF] {shot} 缺关键帧，先出图", flush=True)
            manifest.setdefault(shot, {})["status"] = "missing_keyframe"
            save_manifest(manifest)
            continue
        # Seedance 最短 4 秒：短镜头生成 4 秒后按 shots.json 截取
        dur = max(4, durations.get(shot, 4))
        prompt = MOTION[shot] + " " + CONSTRAINT
        print(f"[submit] {shot} duration={dur}s", flush=True)
        d, err = submit(prompt, kf, dur)
        if not d:
            print(f"[FAIL-SUBMIT] {shot}: {err}", flush=True)
            manifest.setdefault(shot, {})["error"] = str(err)[:400]
            save_manifest(manifest)
            continue
        manifest.setdefault(shot, {}).update(
            {"thread_id": d["thread_id"], "run_id": d["run_id"],
             "web_thread_link": d.get("web_thread_link"), "model": MODEL,
             "resolution": RESOLUTION, "generated_duration_s": dur,
             "shot_duration_s": durations.get(shot),
             "keyframe": f"keyframes/{shot}.png",
             "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
        save_manifest(manifest)
        res = poll(d["thread_id"], d["run_id"])
        out_path = find_output(res)
        if out_path:
            shutil.copy(out_path, dest)
            manifest[shot]["video_path"] = f"clips/{shot}.mp4"
            manifest[shot]["status"] = "generated"
            print(f"[ok] {shot} -> {dest}", flush=True)
        else:
            manifest[shot]["status"] = res.get("status", "unknown")
            manifest[shot]["error"] = json.dumps(res, ensure_ascii=False)[:500]
            print(f"[FAIL] {shot} status={res.get('status')}", flush=True)
        save_manifest(manifest)
    print("[done] 全部镜头处理完毕", flush=True)


if __name__ == "__main__":
    main()
