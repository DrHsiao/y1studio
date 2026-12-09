"""11-22 13:2x john：「1.H3畫質自然非常好，可惜店長變了一個人。2.把活動照片用H3造1組對照，x04 從外部看進測音間的方式不好，
感覺像遺照，要想辦法自然一點或是移除掉換別的方式呈現」＋「可以立即切換顯卡作業」。
H3 第 4 輪（id h3v4_*），沿用 queue_h3_opt_1122.py 的官方 PE 格式，改：
  1. 店長參考圖換第 2 版 refs_mgr2_1122/（queue_mgr_ref2_1122.py：只撫平眼下，長相、笑容、年紀照 canon）；
     提示詞拿掉「about 30 years old」（第 3 輪店長變年輕、變瘦＝換人的另一個推手），改寫「保留她自己的長相和年紀」。
  2. 活動 p01～p03（沒有店長）：參考圖用 FLUX 活動版修掉耳背機的乾淨底圖 bte2/clean_p0*.png，只借構圖、人物位置、衣服、房間，
     臉、皮膚、手、細節全部 H3 重畫 → 跟 FLUX 那組一張對一張比。長輩耳朵朝鏡頭、什麼都不戴，拍好用 ite_comp 合成耳內式。
  3. x04 不再從隔音室小窗看進去（像遺照）：x04o＝隔音室門開著、從側面看長輩戴耳機舉手；x04d＝不用隔音室，長輩坐在檢查桌旁戴耳機舉手。
用法：python3 queue_h3_v4_1122.py --promo | --fresh | --mgr [--dry] [--only p01,x04o]"""
import glob
import json
import os
import sys

import queue_h3_opt_1122 as h3o
from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
B2 = "/mnt/hdd/studio/web/bte2"
MR2 = "/home/john/studio/web/refs_mgr2_1122"
SEEDS = {"a": 7101, "b": 8202}
SIZE = (2752, 1536)

STYLE_HOME = ("The photograph is a wide 16:9 banner: warm lifestyle photography, soft natural window light, 50mm lens, natural true-to-life "
              "colors, crisp focus on the faces.")
EAR = "The {who}'s ear that faces the camera is clearly visible, bare and natural, with clear skin and hair around and behind it."
PHONE = "The back of the phone is plain matte black."


def promo_shot(k, desc, scene, people, who, side):
    return " ".join([
        f"The photo of {desc} in <Picture 1> is <Subject 1>.",
        "The target image is a natural lifestyle photograph of the same moment, newly photographed with a real camera.",
        "<Subject 1> serves as a reference for the composition, camera angle, the people's positions, poses and clothing, and the room; "
        "their faces, skin, hair, hands and every fine detail are newly rendered as a crisp, natural photograph.",
        scene, people, EAR.format(who=who), PHONE,
        "There is exactly one elderly person in the picture, and nobody wears a hearing aid or earphones.",
        "The people are in the right half of the frame, and the left third is a calm, softly blurred part of the room with open space.",
        h3o.ELDER_SKIN, STYLE_HOME, h3o.HANDS, h3o.CLEAN])


PROMO = {
    "p01": ([f"{B2}/clean_p01.png"], promo_shot(
        "p01", "a grandmother and her granddaughter looking at a phone together on a sofa",
        "Morning at home on a light fabric sofa by a bright window, with a cup of tea on the side table.",
        "An elderly Taiwanese woman in her early 70s with short neat gray hair and a soft lilac cardigan holds a plain black smartphone in both "
        "hands at chest height, listening closely with a delighted, focused smile, its screen facing her; her granddaughter of about 20 sits close "
        "beside her, leaning in to look at the phone and cheering her on.", "grandmother", "right")),
    "p02": ([f"{B2}/clean_p02.png"], promo_shot(
        "p02", "a grandfather and his young granddaughter laughing over a phone on a sofa",
        "A bright Taiwanese apartment living room.",
        "An elderly Taiwanese man in his 70s with neat gray hair and a light gray cardigan sits on the sofa holding a plain black smartphone, its "
        "screen facing him; his granddaughter of about 10 with black hair in a ponytail and a yellow sweater sits close beside him, leaning on his "
        "shoulder and looking at the phone with him, both laughing happily.", "grandfather", "left")),
    "p03": ([f"{B2}/clean_p03.png"], promo_shot(
        "p03", "a father and his adult son at a breakfast table",
        "Early morning at a small wooden dining table by a sunny window in a Taiwanese apartment, with a cup of tea and a small plate of steamed buns.",
        "An elderly Taiwanese man in his late 60s with short gray hair and a navy polo shirt holds a plain black smartphone in one hand at chest "
        "height, its screen facing him, listening with a calm, pleased smile as part of his daily routine; his son in his early 40s sits across "
        "the corner of the table with a cup of coffee, smiling at him.", "father", "left")),
}

# 13:5x --fresh：上面 PROMO 版 H3 幾乎照抄 FLUX 構圖（只是細節重畫），另做一組 H3 從頭構圖的（參考圖只給牆面色票）
SWATCH = f"{B2}/swatch_cream.png"
PEOPLE = {
    "p01": ("Morning at home on a light fabric sofa by a bright window, with a cup of tea on the side table.",
            "An elderly Taiwanese woman in her early 70s with short neat gray hair and a soft lilac cardigan holds a plain black smartphone in both "
            "hands at chest height, listening closely with a delighted, focused smile, its screen facing her; her granddaughter of about 20 with long "
            "black hair and a cream sweater sits close beside her, leaning in to look at the phone and cheering her on.", "grandmother"),
    "p02": ("A bright Taiwanese apartment living room with a fabric sofa and soft window light.",
            "An elderly Taiwanese man in his 70s with neat gray hair and a light gray cardigan sits on the sofa holding a plain black smartphone, its "
            "screen facing him; his granddaughter of about 10 with black hair in a ponytail and a yellow sweater sits close beside him, leaning on "
            "his shoulder and looking at the phone with him, both laughing happily.", "grandfather"),
    "p03": ("Early morning at a small wooden dining table by a sunny window in a Taiwanese apartment, with a cup of tea and a small plate of steamed buns.",
            "An elderly Taiwanese man in his late 60s with short gray hair and a navy polo shirt holds a plain black smartphone in one hand at chest "
            "height, its screen facing him, listening with a calm, pleased smile as part of his daily routine; his son in his early 40s sits across "
            "the corner of the table with a cup of coffee, smiling at him.", "father"),
}


def fresh_shot(scene, people, who):
    return " ".join([
        "The soft warm cream color in <Picture 1> is <Subject 1>.",
        "The target image is a natural lifestyle photograph of a family moment at home, taken with a real camera.",
        "<Subject 1> serves as a weak reference for the color of the walls.",
        scene, people, EAR.format(who=who), PHONE,
        "There is exactly one elderly person in the picture, and nobody wears a hearing aid or earphones.",
        "The people are in the right half of the frame, and the left third is a calm, softly blurred part of the room with open space.",
        h3o.ELDER_SKIN, STYLE_HOME, h3o.HANDS, h3o.CLEAN])


# ── 有店長的鏡頭（參考圖第 2 版定了才排）────────────────────────
MGR_REL = ("<Subject 1> is partially preserved; her facial identity, age, face shape, eye shape, nose, lips and hairstyle remain exactly as in "
           "the reference, while her clothing, pose, expression, lighting and setting change.")
SKIN = ("<Subject 1> wears a crisp, perfectly plain, well-fitted white lab coat over a navy blue top. Her face keeps her own features and age "
        "from the reference, with smooth, even and luminous skin: the skin under her eyes and at the outer corners of her eyes is smooth and "
        "taut, and the skin beside her nose and mouth stays smooth while she smiles. Her smile is gentle and soft, her eyes open, bright and "
        "relaxed. A large soft frontal light at eye level wraps her face evenly, giving a satin-matte, softly glowing complexion, with crisp "
        "focus on her eyes.")
X04 = {
    "x04o": ("The target image shows <Subject 1> at the hearing test desk of <Subject 2> running a hearing test, with the sound booth door open "
             "beside her.",
             ["The heavy sound booth door stands wide open on the left side of the desk, and the camera looks in at an angle from the side: inside "
              "the booth an elderly Taiwanese man in his 70s with gray hair and a light blue shirt sits in profile on a chair, wearing plain gray "
              "test headphones, raising one hand with a small smile because he just heard a tone. <Subject 1> sits at the desk in the foreground on "
              "the right, turned toward him, one hand on the plain test console, smiling warmly as she watches him. His daughter, a Taiwanese woman "
              "in her early 40s with shoulder-length dark hair and a beige sweater, stands in the open doorway with a hand on the door frame, smiling. "
              "Everyone is in the same bright room, naturally lit. The picture contains exactly one elderly person. "
              + h3o.WIDE, h3o.ELDER_SKIN]),
    "x04d": ("The target image shows <Subject 1> giving a hearing test at the desk of <Subject 2> to an elderly man sitting right beside her, "
             "with his daughter next to him.",
             ["An elderly Taiwanese man in his 70s with gray hair and a light blue shirt sits at the end of the white test desk, wearing plain gray "
              "test headphones and raising one hand with a pleased smile because he just heard a tone. <Subject 1> sits at the desk beside him on "
              "the right, one hand on a small plain test console, looking at him with a warm, encouraging smile. His daughter, a Taiwanese woman in "
              "her early 40s with shoulder-length dark hair and a beige sweater, sits on his other side with one hand resting on his arm, smiling. "
              "The three of them sit close together in the bright test room, with the sound booth softly blurred in the background. The picture "
              "contains exactly one elderly person. " + h3o.WIDE, h3o.ELDER_SKIN]),
}


def mgr_shots():
    """第 3 輪的店長鏡頭＋新 x04，參考圖換第 2 版、皮膚段落換掉。"""
    o = dict(MGR_FRONT=f"{MR2}/mgr_front_a.png", MGR_34R=f"{MR2}/mgr_34r.png", MGR_34L=f"{MR2}/mgr_34l.png")
    swap = {h3o.MGR_FRONT: o["MGR_FRONT"], h3o.MGR_34R: o["MGR_34R"], h3o.MGR_34L: o["MGR_34L"]}
    out = {}
    for k in ("w01", "w03", "w05", "x07", "x12", "x16", "i02", "i03", "p04", "p05"):
        imgs, prompt = h3o.SHOTS[k]
        prompt = prompt.replace(h3o.MGR_REL, MGR_REL).replace(h3o.SKIN, SKIN)
        assert "about 30" not in prompt, k
        out[k] = ([swap.get(p, p) for p in imgs], prompt)
    rd = "The hearing test room with a white desk and a sound booth in <Picture {n}> is <Subject 2>."
    rr = ("<Subject 2> serves as a weak reference for the setting; its white desk, sound booth and bright clinical feel stay recognizable "
          "while the camera angle and arrangement may vary.")
    for k, (ov, det) in X04.items():
        out[k] = ([o["MGR_34L"], h3o.AUDIO], h3o.shot([h3o.MGR.format(n=1), rd.format(n=2)], ov, [MGR_REL, rr.format(n=2)],
                                                     [*det, SKIN, h3o.STYLE, h3o.HANDS, h3o.CLEAN]))
    return out


def main():
    dry = "--dry" in sys.argv
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    tag = "h3v4"
    if "--fresh" in sys.argv:
        shots, w8, tag = {k: ([SWATCH], fresh_shot(*v)) for k, v in PEOPLE.items()}, 43, "h3v4f"
    elif "--promo" in sys.argv:
        shots, w8 = PROMO, 44
    elif "--mgr" in sys.argv:
        assert os.path.isdir(MR2), "參考圖第 2 版還沒定"
        shots, w8 = mgr_shots(), 42
    else:
        sys.exit(__doc__)
    n = 0
    for i, (k, (imgs, prompt)) in enumerate(shots.items()):
        if only and k not in only:
            continue
        for ab in ("a", "b"):
            jid = f"{tag}_{k}_{ab}"
            for p in imgs:
                assert os.path.exists(p), p
            assert "Picture 1" in prompt and "<Subject 1>" in prompt, jid
            j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": SEEDS[ab], "weight": w8, "image_paths": imgs, "prompt": prompt,
                 "width": SIZE[0], "height": SIZE[1], "requires": REQ,
                 "note": "11-22 H3 第 4 輪：店長參考圖第 2 版（不換人）／活動 H3 對照組／x04 新構圖"}
            f = f"{Q}/978{'4' if tag == 'h3v4f' else '3'}{i:02d}{ab}h_{jid}.json"
            if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
                continue
            n += 1
            if dry:
                print(os.path.basename(f), len(prompt))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
