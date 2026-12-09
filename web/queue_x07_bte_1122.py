"""11-22 02:2x x07（店長幫長輩戴、女兒陪）：c～f 四張機身都畫在耳朵前面（靠臉那側）。
e 的店長臉最平滑（皮膚正面描述）→ 拿 e 當 Picture 1，FLUX.2 只改助聽器的位置：機身改到耳朵後面、手指在耳後扶著。
「戴到一半」的鏡頭不能直接修掉再貼（手會捏空氣），所以先試讓模型移位置，3 個種子；
另排 1 張只修掉助聽器（bte1_x07）當第二段合成的退路。
03:3x 結果：bte1m a～c 機身仍在耳前（b、c 還變大蓋住耳朵）、bte1_x07 沒修掉（手捏著，模型不肯拿掉）→ 全不用。
改走已驗證的路：重拍 x07 g～j「已經戴好、店長一指輕碰耳朵上緣確認」——機身沒被手捏著，
畫錯也能照 x14／x17 第一段修掉、第二段貼耳後。皮膚用正面描述（e 的提示詞）。
04:3x 結果：選 g（一位長輩、女兒雙手扶肩、店長一指碰耳後、臉平滑）；機身畫在耳前但沒被手捏著 → 第一段 bte1_x07g 修掉（2 個種子）。
h 兩個女兒太擠、i 兩位長輩、j 機身塞耳內且店長手蓋住耳後（沒地方貼）。
weight 26。用法：python3 queue_x07_bte_1122.py [--g | --s1] [--dry]（--g＝排 g～j 重拍；--s1＝g 的第一段）"""
import glob
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
O = "/mnt/hdd/studio/output/20261122"
BASE = f"{O}/web6_x07_f2d_e/f_00001_.png"
KEEP = ("Edit Picture 1 and keep everything else exactly the same: the same people, faces, expressions, hair, skin, clothing, "
        "pose, background, lighting, colors and framing. ")
MOVE = ("Only fix the hearing aid the woman in the white coat is putting on the elderly man's ear. It is a behind-the-ear hearing aid: "
        "its small beige body must sit BEHIND his ear, tucked in the narrow gap between the back of the ear and the side of his head, "
        "mostly hidden by the ear itself. Only a thin clear tube curves over the top of the ear and goes down into the ear opening. "
        "Nothing sits on the cheek side of the ear, and the front of the ear and the earlobe are bare. "
        "Her fingertips hold the beige body behind his ear; her hands stay natural with five fingers each.")
CLEAN = ("Only remove the hearing aid and its thin tube from the elderly man's ear, so his ear is completely bare and natural. "
         "The woman in the white coat keeps her fingertips lightly touching the top and back of his ear, as if checking the fit.")
TAIL = " Do not add anything new. No text anywhere."


ACT_OLD = ("the woman in the lab coat gently hooks the small hearing aid from Picture 2 over the top of the elderly man's right ear so that "
           "its body rests BEHIND the ear, hidden between the ear and the head (on the elderly man's ear, not her own); nothing is in front of the ear or on the cheek.")
ACT_NEW = ("the elderly man is already wearing the small hearing aid from Picture 2 on his right ear: its beige body is hidden BEHIND the ear, "
           "between the ear and the head, and only a thin clear tube curves over the top of the ear into the ear opening; nothing is in front of "
           "the ear or on the cheek. The woman in the lab coat, standing slightly behind him, lightly touches the top edge of his ear with one "
           "fingertip to check the fit, and her other hand rests on the back of his chair. Nobody else wears a hearing aid.")


def jobs2():
    m = json.load(open(f"{O}/web6_x07_f2d_e/meta.json"))
    assert ACT_OLD in m["prompt"]
    prompt = m["prompt"].replace(ACT_OLD, ACT_NEW)
    for tag, sd in (("g", 2311), ("h", 5311), ("i", 6611), ("j", 9411)):
        yield f"97524{tag}f", {"id": f"web6_x07_f2d_{tag}", "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 26,
                               "image_paths": m["image_paths"], "prompt": prompt, "width": 1600, "height": 900,
                               "note": "11-22 x07 重拍：已戴好、店長一指輕碰耳朵上緣（機身不被手捏著，畫錯可兩段式）"}


def jobs_s1():
    g = f"{O}/web6_x07_f2d_g/f_00001_.png"
    what = ("Only remove the hearing aid and its thin hook from the elderly man's right ear, so his ear is completely bare and natural, "
            "with normal skin and gray hair around it. The woman in the white coat keeps her fingertips lightly touching the back edge of his ear.")
    for tag, sd in (("a", 2311), ("b", 4422)):
        yield f"97525{tag}f", {"id": f"bte1_x07g_{tag}", "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 27,
                               "image_paths": [g], "prompt": KEEP + what + TAIL, "width": 1600, "height": 900,
                               "note": "11-22 x07 g：兩段式第一段（修掉耳前的助聽器）"}


def jobs():
    m = json.load(open(f"{O}/web6_x07_f2d_e/meta.json"))
    for tag, sd in (("a", 4011), ("b", 7311), ("c", 8811)):
        yield f"97522{tag}f", {"id": f"bte1m_x07_{tag}", "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 26,
                               "image_paths": [BASE], "prompt": KEEP + MOVE + TAIL, "width": 1600, "height": 900,
                               "note": "11-22 x07 e：機身從耳前移到耳後（模型移位置）"}
    yield "97523af", {"id": "bte1_x07", "kind": "edit_flux2dev", "card": "5717", "seed": int(m["seed"]), "weight": 25,
                      "image_paths": [BASE], "prompt": KEEP + CLEAN + TAIL, "width": 1600, "height": 900,
                      "note": "11-22 x07 e：兩段式第一段（修掉助聽器，合成的退路）"}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for pre, j in (jobs2() if "--g" in sys.argv else jobs_s1() if "--s1" in sys.argv else jobs()):
        f = f"{Q}/{pre}_{j['id']}.json"
        if glob.glob(f"{Q}/*_{j['id']}.json*") or glob.glob(f"{Q}/done/*_{j['id']}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{j['id']}"):
            continue
        n += 1
        if dry:
            print(os.path.basename(f), j["seed"], j["prompt"][-300:])
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
