"""11-21 21:5x john 定「都先採用 FLUX.2 兩段式做圖」後的補拍（審完 b 版）：
- x13：a 版長輩耳背型戴對，但女兒耳朵上也多一個 → 兩段式第一段只修女兒那個（之後 patch_back 只貼回女兒耳朵）。
- w01：a、b 兩版店長眼下都有淡紋 → 同提示詞再換兩個種子（c、d）。
weight 25：排在今晚 FLUX.2 b 版（30）之後、x07 Qwen 版（20）之前。用法：python3 queue_fix_1121b.py [--dry]"""
import glob
import json
import os
import sys

from queue_bte_fix_1121 import KEEP, TAIL

Q = "/mnt/hdd/studio/queue"
O = "/mnt/hdd/studio/output/20261121"


def jobs():
    m = json.load(open(f"{O}/web6_x13_f2d_a/meta.json"))
    yield "97510af", {"id": "bte1_x13", "kind": "edit_flux2dev", "card": "5717", "seed": int(m["seed"]), "weight": 25,
                      "image_paths": [f"{O}/web6_x13_f2d_a/f_00001_.png"],
                      "prompt": KEEP + "Only remove the small hearing device from the ear of the younger woman on the right (dark shoulder-length "
                                       "hair, cream sweater), so her ear is completely bare and natural. The elderly man keeps his hearing aid "
                                       "exactly as it is." + TAIL,
                      "width": 1600, "height": 900, "note": "11-21 兩段式第一段：x13 女兒耳朵多的那個修掉"}
    # 22:3x 補：p02 a、b 兩版機身都在耳朵前面（b 長輩臉上斑較多）→ a 版做兩段式第一段
    m = json.load(open(f"{O}/promo3_p02_f2d_a/meta.json"))
    yield "97512af", {"id": "bte1_p02", "kind": "edit_flux2dev", "card": "5717", "seed": int(m["seed"]), "weight": 25,
                      "image_paths": [f"{O}/promo3_p02_f2d_a/f_00001_.png"],
                      "prompt": KEEP + "Only remove the hearing aid and its thin wire from the elderly man's ear, so his ear is completely bare "
                                       "and natural, with normal skin and gray hair around it. The little girl's ears stay bare." + TAIL,
                      "width": 1600, "height": 900, "note": "11-21 兩段式第一段：p02 修掉畫在耳前的助聽器"}
    w = json.load(open(f"{O}/web6_w01_f2d_a/meta.json"))
    for tag, sd in (("c", 4055), ("d", 6055)):
        yield f"97511{tag}f", {"id": f"web6_w01_f2d_{tag}", "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 25,
                               "image_paths": w["image_paths"], "prompt": w["prompt"], "width": 1600, "height": 900,
                               "note": "11-21 w01 a、b 眼下淡紋 → 換種子再拍"}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for pre, j in jobs():
        f = f"{Q}/{pre}_{j['id']}.json"
        if glob.glob(f"{Q}/*_{j['id']}.json*") or glob.glob(f"{Q}/done/*_{j['id']}.json*") or os.path.exists(f"{O}/{j['id']}"):
            continue                                   # 已排過／做過的不重排
        n += 1
        if dry:
            print(os.path.basename(f), j["seed"], j["prompt"][-160:])
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
