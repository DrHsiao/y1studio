"""11-18 11:2x john 給手繪平面圖後回頭查已選定的鏡頭：mt02 s02（以凡在玻璃門外往裡看）左邊多一張電腦桌＋螢幕，
平面圖上那裡是小圓桌 → 跟 mt03 s02 托盤一樣，用修圖模型只換那一塊（d1／d2，種子 55／66），畫面其他不動。
退路：裁掉左邊（picks_1118 的 crop 模式）。
用法：python3 requeue_1118d.py [--dry]"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402

SRC = sorted(glob.glob("/mnt/hdd/studio/output/2026111[78]/mt02_s02_a/f_*.png"))[-1]
PROMPT = ("Keep this exact photo unchanged: the same young man seen from behind outside the glass door, the same glass door frame, "
          "the same red wall with the logo, the same white reception counter, the same black leather sofa on the right, the same black TV high on the wall at the top left, "
          "the same lighting, framing and colors. Change only one thing, on the left side of the picture inside the store: remove the computer desk, "
          "the computer monitors, the keyboard and the papers completely. In their place stands one small white round table with a red-and-white egg chair, "
          "on the same gray striped carpet. No desk, no computer, no screens anywhere except the TV high on the wall. No readable text.")


def main():
    dry = "--dry" in sys.argv
    for v, seed in (("d1", 55), ("d2", 66)):
        j = {"id": f"mt02_s02_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": [SRC],
             "prompt": PROMPT, "width": 1280, "height": 720, "note": "11-18 照平面圖：左邊電腦桌換成小圓桌"}
        name = f"231{v}_{j['id']}.json"
        if dry:
            print(name, SRC, PROMPT[:120])
            continue
        f = f"{m1.Q}/{name}"
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 2 件")


if __name__ == "__main__":
    main()
