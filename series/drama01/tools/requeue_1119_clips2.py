"""11-19 13:3x 審 6 段新動態：mt01 s07 櫃檯後冒出陌生人、mt01 s09 秀英把頂針拿到嘴邊、mt02 s06 店長變半透明消失 → 改提示詞換種子重跑。
（舊版 11-15／17 的 s07、s09 也一樣冒人、咬頂針＝模型習慣；i2v 是 cfg 1，負面提示無效，只能靠正面提示＋種子。）
劇照沿用 requeue_1119_clips.py 已放進 ComfyUI input 的 drama_pick_*_1119.png。備案：定稿劇照做慢推鏡（kenburns_1119.py）。
用法：python3 requeue_1119_clips2.py [--dry]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402

INP = "/mnt/hdd/studio/input"
PROMPTS = {
    ("mt01", "s07"): "A still life on an empty shop counter in the quiet morning: an old wooden sewing box with colored threads and a brass "
                     "thimble, in front of a framed yellowed old photograph on the red wall. Very slow, smooth camera push-in toward the "
                     "framed photograph. The shop stays completely empty the whole time, no person anywhere in the frame; only one loose "
                     "thread stirs slightly. Locked, steady camera, nostalgic warm light, shallow depth of field.",
    ("mt01", "s09"): "Slow, smooth lateral camera pan from the elderly woman's side profile, the corner of her mouth twitching into a faint "
                     "smile, across to the brass thimble resting between her fingers, then to the rim of the paper cup of warm water. Her "
                     "hand stays low and still beside the cup the whole time; she only looks at the thimble. Realistic, smooth soft skin, "
                     "soft warm light, steady camera.",
    ("mt02", "s06"): "The woman in the white lab coat sits beside the young man on the black leather sofa and speaks to him softly with a "
                     "gentle smile, nodding slightly; he keeps his head down, then his shoulders relax a little. Both stay seated in the "
                     "same place the whole time, fully visible. Gentle handheld camera with a slight natural sway. Realistic, natural "
                     "motion, soft warm light.",
}


def main():
    dry = "--dry" in sys.argv
    for k, ((ep, sid), p) in enumerate(PROMPTS.items()):
        name = f"drama_pick_{ep}_{sid}_1119.png"
        assert os.path.exists(f"{INP}/{name}"), name
        j = {"id": f"{ep}_{sid}_clip2", "kind": "i2v", "card": "5717", "image": name, "seed": 3303,
             "prompt": "Cinematic live-action film shot, photorealistic. " + p,
             "width": 1280, "height": 720, "length": 81, "note": "11-19 動態重跑（冒人／咬頂針／變透明）"}
        f = f"{m1.Q}/931{k}_{j['id']}.json"
        if dry:
            print(os.path.basename(f), j["prompt"][:100])
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {len(PROMPTS)} 段")


if __name__ == "__main__":
    main()
