"""11-23 00:2x john：「m01就按照AI思路出場」→ 我規劃第一組 m01 情境照（H3，直式 4:5 1728×2160，下面 1/3 留圖卡標題區）。
題材跟 john-33 11-22 晚加的熱門題（hot：通勤戴耳機、線上課程／視訊、運動戴耳機、耳機音量、年輕人保護聽力）對齊，
再加一張當「陪長輩的年輕家人」（陪阿嬤練每日聽練，阿嬤戴 H3 畫的膚色耳內式；john 11-23：長輩也挑看起來較年輕、樣貌好的）。
Picture 1＝/home/john/studio/models/m01/m01_front.png（長相基準）。每個情境 2 個種子。weight 58。
用法：python3 queue_model_m01_scenes_1123.py [--dry]"""
import glob
import json
import os
import sys

import queue_h3_v5_1122 as v5
from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
FRONT = "/home/john/studio/models/m01/m01_front.png"
SEEDS = {"a": 7101, "b": 8202}
DEF = "The young woman in <Picture 1> is <Subject 1>. "
REL = ("<Subject 1> is partially preserved; her facial identity, face shape, eyes, brows, nose, lips, hairstyle, hair color, bangs, makeup "
       "and age remain exactly the same, while her clothing, pose, expression, lighting and setting change. ")
FRAME = ("Vertical 4:5 frame: her face sits in the upper half of the frame, and the lower third is calm and uncluttered (her top, the table "
         "or soft background), leaving room for a title. ")
STYLE = ("Candid lifestyle photography, natural soft light, shallow depth of field, natural true-to-life colors, real photographic detail, crisp "
         "focus on her face. Every hand is natural with five fingers. All clothing, screens, devices and surroundings are plain, with no "
         "readable text, signs or logos.")
SCENES = {
    "commute": ("The target image is a candid photo of <Subject 1> riding a bright, uncrowded metro train while listening with earphones. ",
                "She stands by the train door holding a handrail with one hand and her phone in the other, wearing plain white wired "
                "earphones, looking down at her phone with a soft smile. She wears a light beige trench coat over a plain white top. The train "
                "interior is clean and softly blurred, with plain walls and windows and no signs. "),
    "volume": ("The target image is a candid photo of <Subject 1> in a cozy cafe turning down the volume on her phone while wearing earphones. ",
               "She sits on a soft sofa by a window wearing plain white wired earphones and a plain navy ribbed sleeveless high-neck top, "
               "holding her phone in both hands with the screen facing her and pressing the side volume button with her thumb, with a calm, "
               "thoughtful smile. The back of the phone is plain. A latte on the small table, warm window light. "),
    "online": ("The target image is a candid photo of <Subject 1> attending an online class at home with earphones. ",
               "She sits at a tidy wooden desk at home wearing plain white wired earphones and a soft cream knit sweater, smiling at a laptop "
               "whose plain back faces the camera, a notebook and pen beside it. Bright natural window light, a plant in the background. "),
    "run": ("The target image is a candid photo of <Subject 1> jogging in a riverside park with small earbuds. ",
            "She jogs along a riverside path in the morning wearing small plain white wireless earbuds, a plain navy sports top and a plain "
            "black zip jacket, her hair in a low ponytail with her bangs, smiling, with green trees and soft river light behind her. "),
    "rest": ("The target image is a candid photo of <Subject 1> taking one earphone out to rest her ears on a park bench. ",
             "She sits on a wooden park bench under green trees, gently taking one plain white wired earphone out of her ear with her "
             "fingertips while the other earphone stays in, eyes closed for a moment with a relaxed, contented smile. She wears the plain "
             "navy ribbed sleeveless high-neck top. "),
}


def jobs():
    for k, (ov, sc) in SCENES.items():
        p = DEF + ov + REL + sc + FRAME + STYLE
        for ab in "ab":
            yield f"m01s_{k}_{ab}", [FRONT], p, SEEDS[ab]
    # 陪阿嬤練每日聽練（她當年輕家人；阿嬤戴 H3 畫的膚色耳內式）
    png, d, r, w = v5.HA["i"]
    p = (DEF + d.format(n=2, s=2) + " The target image is a warm photo of <Subject 1> helping her grandmother do a short listening exercise on "
         "a phone at home. " + REL + r.format(s=2) + " They sit close together on a light fabric sofa by a bright window. Her grandmother, a "
         "graceful Taiwanese woman in her early 70s who looks young for her age, with neat short silver hair, bright eyes, a warm smile and a "
         "soft lilac cardigan, holds a plain black smartphone with the screen facing them; <Subject 1>, in a plain cream knit sweater, leans "
         "in and points gently at the screen, both smiling. " + w.format(who="grandmother", s=2) + " " + v5.only_wearer("grandmother") +
         " The picture contains exactly one elderly person. The back of the phone is plain matte black. " + FRAME + STYLE)
    for ab in "ab":
        yield f"m01s_family_{ab}", [FRONT, png], p, SEEDS[ab]


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, (jid, imgs, prompt, seed) in enumerate(jobs()):
        f = f"{Q}/991{i:02d}h_{jid}.json"
        if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
            continue
        for p in imgs:
            assert os.path.exists(p), p
        j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": seed, "weight": 58, "image_paths": imgs, "prompt": prompt,
             "width": 1728, "height": 2160, "requires": REQ, "note": "11-23 m01 第一組情境照（john：m01 照 AI 思路出場）"}
        n += 1
        if dry:
            print(os.path.basename(f), len(prompt))
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
