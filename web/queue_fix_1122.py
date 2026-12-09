"""11-22 00:3x 審完 11-21 夜班後的補拍：
- x07（幫長輩戴、女兒陪）：FLUX.2 a 店長魚尾紋、b 兩個長輩、Qwen-2.1 版機身畫在耳前 → FLUX.2 換種子重拍。
  同時試 H3 第 2 輪的發現：皮膚改正面描述（拿掉「no 細紋」否定句和毛孔）能不能讓 FLUX.2 也少細紋。
  c、d＝原提示詞；e、f＝同種子、皮膚正面描述（queue_h3_smooth_1121.smooth），四張逐張比。
weight 25。用法：python3 queue_fix_1122.py [--dry]"""
import glob
import json
import os
import sys

from queue_h3_smooth_1121 import smooth

Q = "/mnt/hdd/studio/queue"
O = "/mnt/hdd/studio/output"


def jobs():
    m = json.load(open(f"{O}/20261121/web6_x07_f2d_a/meta.json"))
    sp = smooth(m["prompt"], "x07")
    for tag, sd, prompt, note in (("c", 4011, m["prompt"], "原提示詞"), ("d", 6011, m["prompt"], "原提示詞"),
                                  ("e", 4011, sp, "皮膚正面描述（同 c 種子）"), ("f", 6011, sp, "皮膚正面描述（同 d 種子）")):
        yield f"97520{tag}f", {"id": f"web6_x07_f2d_{tag}", "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 25,
                               "image_paths": m["image_paths"], "prompt": prompt, "width": 1600, "height": 900,
                               "note": f"11-22 x07 換種子重拍：{note}"}
    # 01:0x 補：x05 e 在官網實際大小下鼻子、臉頰有淡雀斑（店長不要斑）→ 換種子＋皮膚正面描述再拍兩張（不用修膚程式）
    m = json.load(open(f"{O}/20261121/web6_x05_f2d_e/meta.json"))
    sp = smooth(m["prompt"], "x05")
    for tag, sd in (("g", 3066), ("h", 5066)):
        yield f"97521{tag}f", {"id": f"web6_x05_f2d_{tag}", "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 24,
                               "image_paths": m["image_paths"], "prompt": sp, "width": 1600, "height": 900,
                               "note": "11-22 x05 e 有淡雀斑 → 換種子、皮膚正面描述"}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for pre, j in jobs():
        f = f"{Q}/{pre}_{j['id']}.json"
        if glob.glob(f"{Q}/*_{j['id']}.json*") or glob.glob(f"{Q}/done/*_{j['id']}.json*") or glob.glob(f"{O}/2026112*/{j['id']}"):
            continue                                   # 已排過／做過的不重排
        n += 1
        if dry:
            print(os.path.basename(f), j["seed"], j["prompt"][-420:])
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
