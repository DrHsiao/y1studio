"""11-22 13:2x john：「H3畫質自然非常好，可惜店長變了一個人」。
原因：queue_mgr_ref_1122.py 的 H3 平滑參考圖（refs_mgr_1122/）把店長改年輕（寫了 about 30）、笑容改成閉嘴、臉變瘦 → 之後照它拍的全換了一個人。
第 2 版：H3 只撫平眼下、眼尾的細紋，其他（長相、笑容、牙齒、表情、年紀、膚色）全部保留，不寫年紀。weight 45（最優先）。
另一條路（ref2_patch_1122.py）：把平滑版的眼下皮膚只貼回 canon 的眼下小塊，五官都用 canon 原圖。
用法：python3 queue_mgr_ref2_1122.py [--dry]"""
import glob
import json
import os
import sys

from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
C = "/home/john/studio/series/drama01/assets/refs/manager/canon"
H3P = ("The woman with short glossy black hair and a white lab coat over a navy top in <Picture 1> is <Subject 1>. "
       "The plain cream background, framing and lighting of <Picture 1> are <Subject 2>. "
       "The target image is the same portrait of <Subject 1>, identical except for the fine lines under her eyes. "
       "<Subject 1> is fully preserved; her identity, age, face shape, cheeks, jawline, eye shape, eyelids, eyebrows, nose, lips, "
       "smile, teeth, expression, head angle, hairstyle, skin tone and clothing remain exactly the same. <Subject 2> is fully preserved. "
       "The thin skin directly under her eyes and at the outer corners of her eyes is smooth and even, with the same natural texture "
       "and tone as her cheeks.")


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, nm in enumerate(("front_a", "34r", "34l")):
        for ab, sd in (("a", 3301), ("b", 5501)):
            jid = f"mref2_h3_{nm}_{ab}"
            f = f"{Q}/9782{i}{ab}h_{jid}.json"
            if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
                continue
            j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": sd, "weight": 45, "image_paths": [f"{C}/ch_mgr_{nm}.png"],
                 "prompt": H3P, "width": 1536, "height": 2048, "requires": REQ,
                 "note": "11-22 john「店長變了一個人」→ 參考圖第 2 版：只撫平眼下，長相全保留"}
            n += 1
            if dry:
                print(os.path.basename(f))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
