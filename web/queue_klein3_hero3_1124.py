"""11-24 14:5x 門市櫃檯重拍第 2 輪的後續（k3w2 檢查結果）：
- hp04：k3w2_hp04_9393 最像本人、皮膚最乾淨、背景沒有人、招牌「睿聲助聽器」畫對 → 定稿（手機鏡頭用程式蓋掉），這輪不再拍。
- hp05：k3w2_hp05_5151 最像本人，但店長背後右邊站著幾個模糊的人（違反「櫃檯裡只有店長」）。
  1) k3w3_hp05_5151bg：FLUX.3 只把背景的人拿掉（成品只貼回背景那兩塊，店長和客人的臉不動）
  2) k3w3_hp05_{種子}：同構圖再拍 3 版，提示詞加「背後沒有任何人、沒有人像海報」
不用任何 H3 產出。用法：/home/john/studio/venv/bin/python queue_klein3_hero3_1124.py [--dry]"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import queue_klein3_web_1124 as kw  # noqa: E402
import queue_klein3_hero2_1124 as h2  # noqa: E402

SRC_5151 = glob.glob("/mnt/hdd/studio/output/20261124/k3w2_hp05_5151/*.png")[0]
BG_EDIT = ("Edit Picture 1. Remove the softly blurred people who are standing in the background behind the manager, on both sides of her "
           "head and at the right edge of the frame, and fill those areas with the same softly blurred plain white wall, shelves and counter "
           "that are already there, so that nobody at all is visible behind the counter except the manager. Keep everything else exactly the "
           "same as in Picture 1: the manager's face, hair, lab coat and hand, the elderly man, the young woman clapping, every hand, the "
           "kraft-paper bag, the counter, the red wall and its sign, the lighting, colors, framing and depth of field. ")
EMPTY_BG = ("Behind the manager there is only the softly blurred red feature wall and a plain white wall with a few shelves: there are no "
            "other people, no mannequins, no standing figures and no posters showing people anywhere in the background. ")
SEEDS = (404, 3131, 7777)


def jobs():
    w, h = kw.HERO
    out = [{"id": "k3w3_hp05_5151bg", "kind": "edit_klein3", "card": "5717", "seed": 5151, "weight": 72, "image_paths": [SRC_5151],
            "prompt": BG_EDIT, "width": w, "height": h,
            "note": "11-24 hp05：k3w2_hp05_5151 最像本人但背後站了人 → 只拿掉背景的人，成品只貼回背景"}]
    for seed in SEEDS:
        out.append({"id": f"k3w3_hp05_{seed}", "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 72,
                    "image_paths": [kw.M1, kw.M2, kw.M3, kw.RECEPT], "prompt": h2.prompt("hp05") + EMPTY_BG, "width": w, "height": h,
                    "note": "11-24 hp05 再拍：同 k3w2 構圖＋背後不准有人"})
    return out


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, j in enumerate(jobs()):
        jid = j["id"]
        f = f"{kw.Q}/99320{i}k_{jid}.json"
        if glob.glob(f"{kw.Q}/*_{jid}.json*") or glob.glob(f"{kw.Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
            continue
        for p in j["image_paths"]:
            assert os.path.exists(p), p
        n += 1
        if dry:
            print(jid, j["width"], j["height"], len(j["image_paths"]), len(j["prompt"]))
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
