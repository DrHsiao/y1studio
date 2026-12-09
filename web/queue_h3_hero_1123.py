"""11-23 john：「做一批活動用的首頁輪播讓我預覽」。
H3 第 5 輪的活動照是照 FB 卡片構圖（人在畫面中間～右邊），放首頁會被左邊 60% 的標題遮罩蓋到（p04、p05 的店長整個在遮罩裡）
→ 首頁專用構圖：人物集中在右邊 40%、左邊 60% 是乾淨柔和的背景（網站標題放那裡）。年輕家人用原創模特兒 m01（john：適時出場）。
長輩戴 H3 照真人戴法畫的膚色耳內式（queue_h3_v5_1122.HA["i"]）；店長用第 2 版參考圖＋SKIN5。每個情境 2 個種子。weight 56。
用法：python3 queue_h3_hero_1123.py [--dry]"""
import glob
import json
import os
import sys

import queue_h3_v5_1122 as v5
from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
M01 = "/home/john/studio/models/m01/m01_front.png"
SEEDS = {"a": 7101, "b": 8202}
HERO = ("Wide 16:9 website hero banner: all the people are grouped together in the right 40% of the frame, and the left 60% of the frame "
        "is a calm, bright, softly blurred part of the room with plenty of empty space and nothing important in it.")
M01_DEF = "The young woman in <Picture {n}> is <Subject {s}>."
M01_REL = ("<Subject {s}> is partially preserved; her facial identity, face shape, eyes, brows, nose, lips, hairstyle, hair color, bangs, "
           "makeup and age remain exactly the same, while her clothing, pose, expression and setting change.")
ELDER = ("who looks young for her age, with neat short silver hair, bright eyes and a warm smile",
         "who looks young for his age, with neat short gray hair, bright eyes and a warm smile")
END = [v5.h3o.ELDER_SKIN, v5.STYLE_HOME, v5.h3o.HANDS, v5.h3o.CLEAN]


def ha(n, s, who):
    png, d, r, w = v5.HA["i"]
    return png, d.format(n=n, s=s), r.format(s=s), w.format(who=who, s=s) + " " + v5.only_wearer(who)


def shots():
    out = {}
    # 1 阿嬤＋m01 在沙發看手機做每日聽練
    png, d, r, w = ha(2, 2, "grandmother")
    out["hp01"] = ([M01, png], v5.h3o.shot(
        [M01_DEF.format(n=1, s=1), d],
        "The target image is a warm home photo of <Subject 1> doing a short listening exercise on a phone with her grandmother on a sofa.",
        [M01_REL.format(s=1), r],
        ["Morning at home on a light fabric sofa by a bright window. A graceful Taiwanese grandmother in her early 70s " + ELDER[0] + " and a soft "
         "lilac cardigan holds a plain black smartphone with the screen facing them, listening with a delighted smile; <Subject 1>, in a plain "
         "cream knit sweater, sits close beside her, leaning in and cheering her on. The back of the phone is plain matte black. " + w,
         "The picture contains exactly one elderly person. " + HERO] + END))
    # 2 阿公＋小孫女
    png, d, r, w = ha(1, 1, "grandfather")
    out["hp02"] = ([png], v5.h3o.shot(
        [d], "The target image is a warm home photo of a grandfather and his young granddaughter laughing over a phone on a sofa.", [r],
        ["A bright Taiwanese apartment living room. A Taiwanese grandfather in his early 70s " + ELDER[1] + " and a light gray cardigan holds a "
         "plain black smartphone with the screen facing him; his granddaughter of about 10 with a black ponytail and a yellow sweater leans on "
         "his shoulder looking at the phone with him, both laughing. The back of the phone is plain matte black. " + w,
         "The picture contains exactly one elderly person. " + HERO] + END))
    # 3 早餐後練：爸爸＋兒子
    png, d, r, w = ha(1, 1, "father")
    out["hp03"] = ([png], v5.h3o.shot(
        [d], "The target image is a warm photo of a father doing a short listening exercise on his phone after breakfast while his adult son smiles.", [r],
        ["Early morning at a small wooden dining table by a sunny window, with a cup of tea and a plate of steamed buns. A Taiwanese man in his late "
         "60s " + ELDER[1] + " and a navy polo shirt holds a plain black smartphone, listening with a calm, pleased smile; his son in his early 40s "
         "in a light blue shirt sits across the corner of the table with a cup of coffee, smiling at him. The back of the phone is plain matte "
         "black. " + w, "The picture contains exactly one elderly person. " + HERO] + END))
    # 4 門市幫設定：店長＋阿嬤＋m01
    png, d, r, w = ha(3, 3, "grandmother")
    rd, rr = v5.h3o.ROOM["rec"]
    out["hp04"] = ([v5.R34, M01, png, v5.RECEPT], v5.h3o.shot(
        [v5.MGR.format(n=1), M01_DEF.format(n=2, s=2), d, rd.format(n=4).replace("<Subject 2>", "<Subject 4>")],
        "The target image shows <Subject 1> at the shop reception counter helping a grandmother set up a phone, while <Subject 2> looks on.",
        [v5.MGR_REL, M01_REL.format(s=2), r, rr.replace("<Subject 2>", "<Subject 4>")],
        ["<Subject 1> stands behind the white counter, leaning forward with a patient smile and pointing gently at a plain black smartphone held "
         "by a graceful Taiwanese grandmother in her early 70s " + ELDER[0] + " and a soft beige blouse, who stands in front of the counter, "
         "smiling as she learns. <Subject 2>, her granddaughter, in a plain cream knit sweater, stands beside her with a hand on her shoulder, "
         "smiling. The back of the phone is plain matte black. <Subject 1> is the only person behind the counter. " + w,
         "The picture contains exactly one elderly person. " + HERO, v5.SKIN5, v5.h3o.STYLE, v5.h3o.HANDS, v5.h3o.CLEAN]))
    # 5 門市兌換：店長＋阿公＋m01
    png, d, r, w = ha(3, 3, "grandfather")
    out["hp05"] = ([v5.R34, M01, png, v5.RECEPT], v5.h3o.shot(
        [v5.MGR.format(n=1), M01_DEF.format(n=2, s=2), d, rd.format(n=4).replace("<Subject 2>", "<Subject 4>")],
        "The target image shows <Subject 1> at the shop reception counter handing a small gift bag to a delighted grandfather, while <Subject 2> claps.",
        [v5.MGR_REL, M01_REL.format(s=2), r, rr.replace("<Subject 2>", "<Subject 4>")],
        ["<Subject 1> stands behind the white counter and, with a bright gentle smile, hands a small plain kraft-paper gift bag with rope handles "
         "to a delighted Taiwanese grandfather in his early 70s " + ELDER[1] + " and a light blue shirt, who stands in front of the counter "
         "receiving it with both hands. <Subject 2>, his granddaughter, in a plain cream knit sweater, stands beside him smiling and clapping "
         "softly, her face fully visible. <Subject 1> is the only person behind the counter. " + w,
         "The picture contains exactly one elderly person. " + HERO, v5.SKIN5, v5.h3o.STYLE, v5.h3o.HANDS, v5.h3o.CLEAN]))
    return out


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, (k, (imgs, prompt)) in enumerate(shots().items()):
        for ab in "ab":
            jid = f"h3hero_{k}_{ab}"
            f = f"{Q}/993{i:02d}{ab}h_{jid}.json"
            if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
                continue
            for p in imgs:
                assert os.path.exists(p), p
            j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": SEEDS[ab], "weight": 56, "image_paths": imgs, "prompt": prompt,
                 "width": 2752, "height": 1536, "requires": REQ, "note": "11-23 首頁活動輪播專用構圖（人在右 40%）"}
            n += 1
            if dry:
                print(os.path.basename(f), len(imgs), prompt.count("<Picture"), len(prompt))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
