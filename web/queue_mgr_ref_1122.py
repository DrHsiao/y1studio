"""11-22 09:1x 店長細紋的根本原因：參考圖本身（drama01 canon 的 ch_mgr_front_a／34r／34l）眼下就有細紋和眼袋，
FLUX.2、H3 照「長相」複製時把細紋一起帶過去。canon 是連續劇共用的資產不動，另做一套官網專用的平滑參考圖：
只把皮膚修到約 30 歲（眼下平、眼尾平、法令紋平），長相、髮型、表情、衣服、背景都不變。
H3 和 FLUX.2 各做一版，挑長相最像、皮膚最乾淨的放到 studio/web/refs_mgr_1122/（只當生成參考，不公開）。
weight 40（最優先）。用法：python3 queue_mgr_ref_1122.py [--dry]"""
import glob
import json
import os
import sys

from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
C = "/home/john/studio/series/drama01/assets/refs/manager/canon"
H3P = ("The woman with short glossy black hair and a white lab coat over a navy top in <Picture 1> is <Subject 1>. "
       "The plain cream background, framing and lighting direction of <Picture 1> are <Subject 2>. "
       "The target image is the same portrait of <Subject 1> with younger, smoother skin. "
       "<Subject 1> is partially preserved; her identity, face shape, eye shape, nose, lips, hairstyle, expression, head angle, pose, "
       "lab coat and navy top remain, while her skin changes to look about 30 years old. <Subject 2> is fully preserved. "
       "The skin under her eyes is now smooth, flat and taut, the outer corners of her eyes are smooth, the skin beside her nose and mouth "
       "is smooth, and her whole complexion is even, clear and softly matte, like a premium skincare advertisement portrait lit by soft "
       "frontal light.")
FXP = ("Edit Picture 1 and keep everything else exactly the same: the same person and identity, face shape, eye shape, nose, lips, hair, "
       "expression, head angle, pose, clothing, background, lighting and framing. Only make her skin look about 30 years old: the skin under "
       "her eyes is smooth, flat and taut, the outer corners of her eyes are smooth, the skin beside her nose and mouth is smooth, and her "
       "complexion is even, clear and softly matte. No text anywhere.")


def jobs():
    for i, n in enumerate(("front_a", "34r", "34l")):
        src = f"{C}/ch_mgr_{n}.png"
        yield f"9780{i}h", {"id": f"mref_h3_{n}", "kind": "edit_h3", "card": "5717", "seed": 3301, "weight": 40, "image_paths": [src],
                            "prompt": H3P, "width": 1536, "height": 2048, "requires": REQ,
                            "note": "11-22 官網專用店長參考圖：H3 只把皮膚修到約 30 歲"}
        yield f"9781{i}f", {"id": f"mref_fx_{n}", "kind": "edit_flux2dev", "card": "5717", "seed": 3301, "weight": 40, "image_paths": [src],
                            "prompt": FXP, "width": 888, "height": 1184,
                            "note": "11-22 官網專用店長參考圖：FLUX.2 只把皮膚修到約 30 歲"}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for pre, j in jobs():
        f = f"{Q}/{pre}_{j['id']}.json"
        if glob.glob(f"{Q}/*_{j['id']}.json*") or glob.glob(f"{Q}/done/*_{j['id']}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{j['id']}"):
            continue
        n += 1
        if dry:
            print(os.path.basename(f), j["kind"], j["width"], j["height"])
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
