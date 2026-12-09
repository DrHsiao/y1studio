"""11-23 11:0x john：「店長照片能再像一點就更好了，可以再請 H3 看一次照片集然後去除臉上的縐紋和細紋」。
第 2 版參考圖（refs_mgr2_1122）是從連續劇 canon 修的，canon 本身比本人圓臉、柔和 → 這版讓 H3 直接看本人照片集
（drama01 refs/manager/src/ 三張：正面×2、3/4 笑；**只當生成參考，不公開**），保留本人的臉型、顴骨、下巴、眼睛、鼻、唇，
換成白袍＋深藍上衣、整齊的齊下巴短髮（側分瀏海）、乾淨米白背景、柔光，皮膚撫平（不寫年紀：寫年紀會把人改掉，見 11-22 第 1 版）。
  A：只給本人三張　B：本人三張＋canon 當衣服髮型參考（weak reference，可能把臉拉回 canon）
各 4 個種子，1536×2048 正面；挑最像的再做 3/4 左右（--34）。weight 70（最優先）。用法：python3 queue_mgr_ref3_1123.py [--34] [--dry]"""
import glob
import json
import os
import sys

from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
SRC = "/home/john/studio/series/drama01/assets/refs/manager/src"
PHOTOS = [f"{SRC}/mgr_ref1_front_2024.jpg", f"{SRC}/mgr_ref2_front_2024.jpg", f"{SRC}/mgr_ref3_34smile.jpg"]
CANON = "/home/john/studio/series/drama01/assets/refs/manager/canon/ch_mgr_front_a.png"
OUT = "/home/john/studio/web/refs_mgr3_1123"
SEEDS = {"a": 3301, "b": 5501, "c": 7101, "d": 8202}

ID = ("The woman with short dark hair in <Picture 1>, <Picture 2> and <Picture 3> is <Subject 1>; the three photos show the same "
      "woman from different angles. ")
KEEP = ("<Subject 1> is partially preserved; her real facial identity stays exactly as in the photos — her slim oval face, high "
        "cheekbones, narrow chin and jawline, eye shape and double eyelids, eyebrows, slender nose, lips and the shape of her smile — "
        "while her skin finish, hairstyle grooming, makeup, clothing, lighting and setting change. ")
LOOK = ("She has short glossy black hair cut just below the jawline in a neat bob with soft side-swept bangs, light natural professional "
        "makeup, and flawless, smooth, even skin like a high-end cosmetics campaign: the skin under her eyes and at the outer corners of "
        "her eyes is perfectly smooth and taut, the skin beside her nose and around her mouth is smooth and firm, her forehead is smooth. "
        "She wears a crisp, perfectly plain white lab coat over a plain navy blue top. Plain seamless light cream studio background, large "
        "soft frontal beauty light, 85mm portrait lens, natural true-to-life colors, crisp focus on her eyes, realistic photograph. "
        "Everything she wears is plain, with no text or logos.")
POSE = {
    "front": "She faces the camera straight on, head and shoulders, with a gentle relaxed smile, lips softly closed, eyes open and calm. ",
    "34r": "Head and shoulders, her face turned three-quarters to her right, with a gentle relaxed smile, eyes open and calm. ",
    "34l": "Head and shoulders, her face turned three-quarters to her left, with a gentle relaxed smile, eyes open and calm. ",
}


def stage_front():
    pa = ID + "The target image is a clean professional head-and-shoulders portrait of <Subject 1>. " + KEEP + POSE["front"] + LOOK
    pb = (ID + "The white lab coat, navy top and neat short black bob hairstyle in <Picture 4> are <Subject 2>. "
          "The target image is a clean professional head-and-shoulders portrait of <Subject 1>. " + KEEP +
          "<Subject 2> serves only as a reference for the clothing and the hairstyle; her face comes only from <Subject 1>. " + POSE["front"] + LOOK)
    for v, imgs, p in (("A", PHOTOS, pa), ("B", PHOTOS + [CANON], pb)):
        for ab in "abcd":
            yield f"mref3{v}_front_{ab}", imgs, p, SEEDS[ab]


def stage_34():
    front = f"{OUT}/mgr_front.png"
    assert os.path.exists(front), "先挑好正面"
    p = ("The woman in <Picture 1> is <Subject 1>. The woman with short dark hair in <Picture 2> and <Picture 3> is the same person, "
         "<Subject 2>, photographed casually. The target image is a clean professional portrait of <Subject 1>. "
         "<Subject 1> is partially preserved; her facial identity, face shape, cheekbones, chin, eyes, eyelids, brows, nose, lips, hairstyle, "
         "skin finish, makeup and clothing remain exactly the same, while her head angle and pose change. <Subject 2> serves as a reference "
         "for how her face looks from the side. ")
    for k in ("34r", "34l"):
        for ab in "ab":
            yield f"mref3_{k}_{ab}", [front, PHOTOS[2], PHOTOS[0]], p + POSE[k] + LOOK, SEEDS[ab]


def main():
    dry = "--dry" in sys.argv
    gen = stage_34() if "--34" in sys.argv else stage_front()
    n = 0
    for i, (jid, imgs, prompt, seed) in enumerate(gen):
        f = f"{Q}/994{i:02d}h_{jid}.json"
        if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
            continue
        j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": seed, "weight": 70, "image_paths": imgs, "prompt": prompt,
             "width": 1536, "height": 2048, "requires": REQ, "note": "11-23 john「店長照片能再像一點…請 H3 看一次照片集、去除皺紋細紋」"}
        n += 1
        if dry:
            print(os.path.basename(f), len(imgs), len(prompt))
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
