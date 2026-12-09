"""11-27 早上審 A2 整批：10 則的「小白充電盒」兩版都畫得像某品牌無線耳機盒（違反「不要像某品牌」）→ 改成圓形乾燥盒重畫（每則 a／b 兩版）。
explain 第 3 種（#125 149 192 213 237 247）、patient 第 1 種（#150 181 188 229）；其他照 queue_review_still_batch_1127.py（同一張畫風參考、同一組規則）。
也把 manifest.json 這 10 則的 prompt／zh 改成新版（review_swap_1127.py 會記進官網 extra）。
用法：/home/john/studio/venv/bin/python queue_review_redo_1127.py [--dry]"""
import json
import os
import sys

import queue_review_still_batch_1127 as B

CASE_OLD = "a small closed white charging case"
CASE_NEW = "a small closed round matte white drying case shaped like a smooth flat pebble"
IDS = [125, 149, 150, 181, 188, 192, 213, 229, 237, 247]


def main():
    dry = "--dry" in sys.argv
    mf = f"{B.OUTDIR}/manifest.json"
    plan = json.load(open(mf))
    n = 0
    for p in plan:
        if p["id"] not in IDS:
            continue
        assert CASE_OLD in p["prompt"], p["id"]
        p["prompt"] = p["prompt"].replace(CASE_OLD, CASE_NEW)
        p["zh"] = p["zh"].replace("充電盒", "乾燥盒")
        p["redo"] = "11-27 充電盒像某品牌耳機盒 → 改乾燥盒重畫"
        for tag, base in (("a", 7000), ("b", 11000)):
            j = {"id": f"rvc{p['id']}_{tag}", "kind": "edit_klein3", "card": "any", "seed": base + p["id"],
                 "image_paths": [B.STYLE_REF], "prompt": p["prompt"], "width": 1248, "height": 832,
                 "note": "11-27 好評插圖 A2 重畫：充電盒改乾燥盒"}
            name = f"964{tag}_{p['id']:03d}.json"
            n += 1
            if dry:
                print(name, p["zh"])
                continue
            f = f"{B.Q}/{name}"
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    if not dry:
        json.dump(plan, open(mf + ".tmp", "w"), ensure_ascii=False, indent=1)
        os.replace(mf + ".tmp", mf)
    print(("（試跑）" if dry else "排好") + f" {n} 件")


if __name__ == "__main__":
    main()
