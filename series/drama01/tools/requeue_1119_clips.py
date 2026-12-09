"""11-19 白天場空檔：6 段動態用「定稿」劇照重做（picks/mtNN/sNN.png，含耳內式合成／裁切後的版本），i2v Wan 2.2、5717。
劇照先複製到 ComfyUI input（studio_night 的 job["image"]），不靠 image_from（舊輸出在 11-17／18 的資料夾，今天找不到）。
用法：python3 requeue_1119_clips.py [--dry]"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
import queue_mt02_04 as m2  # noqa: E402

PK = "/mnt/hdd/studio/series/drama01/picks"
INP = "/mnt/hdd/studio/input"
PROMPTS = {("mt01", s): p for s, p in m1.CLIPS}
PROMPTS.update({(ep, s): p for ep, s, p in m2.CLIPS})
PROMPTS[("mt02", "s06")] = ("The woman in the white lab coat settles down on the black leather sofa beside the young man, on his right "
                            "side; he keeps his head down, but his shoulders relax slightly. Gentle handheld camera with a slight "
                            "natural sway. Realistic, natural motion, soft warm light.")
ORDER = [("mt01", "s07"), ("mt01", "s09"), ("mt02", "s01"), ("mt02", "s06"), ("mt03", "s10"), ("mt04", "s08")]


def main():
    dry = "--dry" in sys.argv
    for k, (ep, sid) in enumerate(ORDER):
        src = f"{PK}/{ep}/{sid}.png"
        assert os.path.exists(src), src
        name = f"drama_pick_{ep}_{sid}_1119.png"
        j = {"id": f"{ep}_{sid}_clip", "kind": "i2v", "card": "5717", "image": name, "seed": 2202,
             "prompt": "Cinematic live-action film shot, photorealistic. " + PROMPTS[(ep, sid)],
             "width": 1280, "height": 720, "length": 81, "note": "11-19 用定稿劇照重做動態"}
        f = f"{m1.Q}/93{k:02d}_{j['id']}.json"
        if dry:
            print(os.path.basename(f), src, j["prompt"][:90])
            continue
        shutil.copy2(src, f"{INP}/{name}")
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {len(ORDER)} 段")


if __name__ == "__main__":
    main()
