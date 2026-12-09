"""11-21 早上審 web4（FLUX.2 [dev] 15 張）→ 3 張重拍：
- x12 接電話：又長出第三隻手（右手拿手機、右下又一隻手在寫字）→ FLUX.2，提示詞寫明「左手拿手機、右手寫字、只有兩隻手」，兩個種子。
- w05 拿耳機：耳機造型怪（掛鎖、兩個耳罩疊在一起）＋耳罩上有假字 → FLUX.2，寫明素面灰色耳機、沒有字，兩個種子。
- x07 幫長輩戴助聽器：店長戴到自己耳朵上（動作錯）→ 照 11-20 規則多人出錯用 Qwen-Image-2.1 補，另加一版 FLUX.2 改寫提示詞。
參考圖照 web4 同一件。用法：python3 queue_web4_redo_1121.py [--dry]"""
import glob
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
O = "/mnt/hdd/studio/output"
COAT = "Her crisp, well-fitted white lab coat"

FIX = {
    "x12": ("She stands behind the white reception counter talking on a cordless phone with a warm smile, writing an appointment on a small notepad (no readable text).",
            "She stands behind the white reception counter with a warm smile. Her LEFT hand holds a slim cordless phone to her left ear; her RIGHT hand writes an appointment on a small notepad lying on the counter (no readable text). She has exactly two hands and two arms, each hand clearly connected to its own white sleeve; nothing else rests on the counter."),
    "w05": ("holding a pair of blue-and-gray hearing test headphones in one hand, smiling at the camera; waist-up shot.",
            "holding a simple pair of plain gray over-ear hearing test headphones in front of her chest with both hands (one thin black headband, two round gray ear cushions, no labels, no tags, no text, nothing hanging from them), smiling at the camera; waist-up shot."),
    "x07": ("she stands beside him and gently places the small hearing aid from Picture 2 behind his ear, both smiling.",
            "she stands close beside him, leaning toward him, and with her fingertips gently places the small hearing aid from Picture 2 behind HIS ear (the elderly man's ear, not her own); he looks pleased, both smiling. Her face and his face are both clearly visible."),
}
JOBS = [("x12", "edit_flux2dev", "f2d", (55, 2055)), ("w05", "edit_flux2dev", "f2d", (66, 2066)),
        ("x07", "edit_qwen21", "q21", (11,)), ("x07", "edit_flux2dev", "f2d", (11,))]


def main():
    dry = "--dry" in sys.argv
    n = 0
    for gi, (key, kind, tag, seeds) in enumerate(JOBS):
        m = json.load(open(glob.glob(f"{O}/20261120/web4_{key}_f2d_a/meta.json")[0]))
        old, new = FIX[key]
        assert old in m["prompt"], key
        prompt = m["prompt"].replace(old, new)
        w, h = (2752, 1536) if kind == "edit_qwen21" else (1600, 900)
        for si, seed in enumerate(seeds):
            j = {"id": f"web5_{key}_{tag}_{'ab'[si]}", "kind": kind, "card": "5717", "seed": seed,
                 "image_paths": m["image_paths"], "prompt": prompt, "width": w, "height": h,
                 "note": f"11-21 web4 審圖重拍 {key}（{kind}）：{new[:40]}…"}
            f = f"{Q}/971{gi}{si}_{j['id']}.json"
            n += 1
            if dry:
                print(os.path.basename(f), kind, w, h, seed)
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
