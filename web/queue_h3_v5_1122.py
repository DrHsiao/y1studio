"""11-22 16:4x john：「1.走H3，店長的細紋用更強烈的提示詞。2.X04o很好，直接用一條斜線隔開兩個空間，一邊是隔音室內的老人，另一邊是家人和店長。
3.耳內式放的位置怪怪的，耳背式有改善，加強描述並學習。不要再畫FLUX和千問了，專攻H3。立刻調用顯卡開拍」
→ 官網 17＋活動 5 全部改 H3（第 5 輪，id h3v5_*），FLUX／千問的排程都移到 queue/hold/flux_stop_1122/。
  1. 店長：參考圖第 2 版（refs_mgr2_1122，同一個人）＋更強的皮膚描述 SKIN5（高級彩妝廣告的無瑕皮膚、眼下平整緊實無摺、眼尾平滑、
     嘴角兩側平滑、溫柔抿嘴或微張的淺笑、臉頰放鬆、眼睛張開——大笑會擠出魚尾紋）。不寫年紀。
  2. x04：一條乾淨的斜線（隔音室牆的白色邊緣）把畫面分成兩個空間：左邊隔音室裡戴耳機舉手的長輩，右邊店長和女兒。4 個種子。
  3. 助聽器讓 H3 畫（程式合成的耳內式 john 看了位置怪），照真人配戴照（refs/products/wearing_dl/，Wikimedia）學到的戴法寫：
     耳內式＝塞在耳窩下半部、緊貼耳道口、就在耳屏後面、外殼平面跟耳朵齊平；
     耳背式＝細長機身貼在耳朵上緣和頭之間的凹槽、側面只露耳朵上緣一條弧、透明細線從耳朵上緣繞下來進耳道、耳朵前面全空。
     戴助聽器的鏡頭兩種都拍（i＝耳內式、b＝耳背式，各 2 個種子），給 john 比。
排序：x04（50）→ 戴助聽器（48）→ 店長其他（46）→ x03、x10（44）。用法：python3 queue_h3_v5_1122.py [--dry] [--only x04,p01]"""
import glob
import json
import os
import sys

import queue_h3_opt_1122 as h3o
from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
R = "/home/john/studio/series/drama01/assets/refs"
MR2 = "/home/john/studio/web/refs_mgr2_1122"
FRONT, R34, L34 = f"{MR2}/mgr_front_a.png", f"{MR2}/mgr_34r.png", f"{MR2}/mgr_34l.png"
FITTING, AUDIO, RECEPT, BOOTH = (f"{R}/store_interior/{n}" for n in ("in_fitting.jpg", "in_audiometer.jpg", "in_reception.jpg", "in_booth.jpg"))
ITE_PNG, RIC_PNG = f"{R}/products/ha_ite.png", f"{R}/products/ha_ric_beige.png"
SEEDS = {"a": 7101, "b": 8202, "c": 9303, "d": 1404}
SIZE = (2752, 1536)

MGR = h3o.MGR
MGR_REL = ("<Subject 1> is partially preserved; her facial identity, face shape, eye shape, nose, lips and hairstyle remain exactly as in the "
           "reference, while her skin finish, clothing, pose, expression, lighting and setting change.")
SKIN5 = ("<Subject 1> wears a crisp, perfectly plain, well-fitted white lab coat over a navy blue top. Her face keeps her own features from the "
         "reference, with flawless, smooth, youthful skin like a high-end cosmetics campaign: the skin under her eyes is perfectly flat, firm and "
         "creaseless, the outer corners of her eyes are perfectly smooth, the skin beside her nose and around her mouth is smooth and firm, and her "
         "cheeks are smooth and softly full. She smiles gently with her lips softly closed or slightly parted, her cheeks relaxed and her eyes wide "
         "open and calm, so her skin stays completely smooth. A large, soft, frontal beauty light at eye level fills every contour of her face "
         "evenly, giving a satin-matte, softly glowing, retouched complexion with crisp focus on her eyes.")
STYLE_HOME = ("The photograph is a wide 16:9 banner: warm lifestyle photography, soft natural window light, 50mm lens, natural true-to-life colors, "
              "crisp focus on the faces.")
ONE = "The picture contains exactly one elderly person."

# ── 助聽器（照真人配戴照學的戴法）──────────────────────────
HA = {
    "i": (ITE_PNG, "The molded in-the-ear hearing aid shell in <Picture {n}> is <Subject {s}>.",
          "<Subject {s}> supplies only the compact molded shape of the hearing aid; its color changes from dark gray to a soft skin-tone beige "
          "that matches the wearer's ear.",
          "The {who} wears <Subject {s}> in the ear that faces the camera, and that ear is clearly visible with the hair tucked behind it: the "
          "small skin-tone shell sits deep in the lower hollow of the ear, snugly at the ear canal opening, tucked right behind the small "
          "cartilage flap in front of the ear canal and under the inner ridge of the ear; its flat outer face is level with the surrounding ear, "
          "so it looks like a smooth, natural part of the ear. The rim of the ear, the area behind and above the ear, the cheek and the temple "
          "are clear and natural."),
    "b": (RIC_PNG, "The small beige behind-the-ear hearing aid in <Picture {n}> is <Subject {s}>.",
          "<Subject {s}> supplies the exact shape and beige color of the hearing aid.",
          "The {who} wears <Subject {s}> on the ear that faces the camera, and that ear is clearly visible with the hair tucked behind it, worn "
          "the correct way: its slim curved beige body rests in the groove between the top of the ear and the head, hugging the back of the "
          "ear's upper rim, so from the side only a thin curved sliver of it shows along the top of the ear; a very thin clear wire runs from its "
          "front end over the top of the ear and down into the ear canal. The front of the ear, the cheek and the temple are completely clear."),
}


def only_wearer(who):
    return f"The {who} is the only person wearing a hearing aid."


def mgr(imgs, room, overview, details, ha=None, who=None, wide=True, elder=True, style=None):
    """店長鏡頭：Subject 1＝店長、Subject 2＝店內（weak reference；room=None＝不在店裡，例如到府）、下一個 Subject＝助聽器。"""
    defs, rels, det = [MGR.format(n=1)], [MGR_REL], list(details)
    if room:
        rd, rr = h3o.ROOM[room]
        defs.append(rd.format(n=2)); rels.append(rr)
    if ha:
        png, d, r, w = HA[ha]
        imgs = imgs + [png]
        s = len(defs) + 1
        defs.append(d.format(n=len(imgs), s=s)); rels.append(r.format(s=s))
        det += [w.format(who=who, s=s), only_wearer(who)]
    if wide:
        det.append(h3o.WIDE)
    return imgs, h3o.shot(defs, overview, rels, det + ([h3o.ELDER_SKIN] if elder else []) + [SKIN5, style or h3o.STYLE, h3o.HANDS, h3o.CLEAN])


def home(overview, scene, ha=None, who=None, ref=None, ref_def=None, ref_rel=None):
    """沒有店長的居家鏡頭：Picture 1＝助聽器商品照（戴的鏡頭）或指定參考圖。"""
    if ha:
        png, d, r, w = HA[ha]
        imgs, defs, rels = [png], [d.format(n=1, s=1)], [r.format(s=1)]
        det = [scene, w.format(who=who, s=1), only_wearer(who)]
    else:
        imgs, defs, rels, det = [ref], [ref_def], [ref_rel], [scene]
    return imgs, h3o.shot(defs, overview, rels, det + [ONE, h3o.WIDE, h3o.ELDER_SKIN, STYLE_HOME, h3o.HANDS, h3o.CLEAN])


PHONE = "The back of the phone is plain matte black."


def shots():
    out = {}
    # x04：斜線分割（john 指定）
    rd = "The hearing test room with a white desk and a sound booth in <Picture 2> is <Subject 2>."
    rr = ("<Subject 2> serves as a weak reference for the setting; its white desk, sound booth and bright clinical feel stay recognizable while "
          "the camera angle and arrangement may vary.")
    out["x04"] = ("s", [L34, AUDIO], h3o.shot(
        [MGR.format(n=1), rd],
        "The target image shows a hearing test seen across two spaces divided by one clean diagonal line: the elderly man inside the sound booth "
        "on one side, and <Subject 1> with his daughter in the test room on the other side.",
        [MGR_REL, rr],
        ["One straight, clean diagonal line divides the frame into two spaces: the thick white edge of the sound booth's glass wall runs from the "
         "top of the frame, about one third from the left, down to the bottom of the frame, about halfway across. On the left side of the line, "
         "inside the quiet, softly lit booth, an elderly Taiwanese man in his 70s with gray hair and a light blue shirt sits on a chair in "
         "three-quarter view, wearing plain gray test headphones and raising one hand with a small, pleased smile because he just heard a tone. "
         "On the right side of the line, in the bright test room, <Subject 1> sits at the white desk with one hand resting on a plain test "
         "console, and his daughter, a Taiwanese woman in her early 40s with shoulder-length dark hair and a beige sweater, stands close beside "
         "her; both look toward him through the glass with warm, encouraging smiles. " + ONE,
         h3o.ELDER_SKIN, SKIN5, h3o.STYLE, h3o.HANDS, h3o.CLEAN]))
    # 戴助聽器的鏡頭（i／b 兩種）
    for ha in "ib":
        out[f"x07{ha}"] = ("w", *mgr([R34, FITTING], "fit",
            "The target image shows <Subject 1> in <Subject 2> checking the fit of the hearing aid worn by an elderly man, while his daughter "
            "stands behind him.",
            ["An elderly Taiwanese man in his 70s with short gray hair and a gray checked shirt sits in a red-and-white egg chair near the "
             "center-right of the frame, smiling, his head turned so that one ear faces the camera. <Subject 1> stands beside him, leaning in "
             "with a warm smile and lightly touching the outer rim of his ear with one fingertip; her fingertip stays on the rim of the ear, "
             "away from his face. Her other hand rests on the back of the chair. His daughter, a Taiwanese woman in her early 40s with "
             "shoulder-length dark hair and a soft gray sweater, stands behind the chair with both hands resting on his shoulders, smiling. "
             "All three faces are fully inside the frame. " + ONE], ha=ha, who="elderly man"))
        out[f"i02{ha}"] = ("w", *mgr([R34], None,
            "The target image shows <Subject 1> on a home visit in a cozy Taiwanese living room, showing a small open hearing aid charging case "
            "to an elderly woman who sits between her and her granddaughter.",
            ["The setting is a tidy, cozy Taiwanese apartment living room in warm afternoon window light. An elderly Taiwanese "
             "woman in her 70s with short gray hair and a soft lilac cardigan sits on a fabric sofa, smiling. Her granddaughter of about 10 sits "
             "close beside her on one side, smiling. <Subject 1> sits on her other side and holds a small open plain white charging case in both "
             "hands at chest height, showing it to her with a warm smile; everyone's hands stay on the case or in their own laps. All three faces "
             "are fully inside the frame. " + ONE], ha=ha, who="elderly woman", style=STYLE_HOME))
        out[f"x08{ha}"] = ("w", *home(
            "The target image is a warm photograph of a grandmother admiring her new hearing aid in a hand mirror while her granddaughter smiles beside her.",
            "An elderly Taiwanese woman in her 70s with short gray hair and a soft lilac cardigan sits by a bright window at home holding a small "
            "round hand mirror, smiling at her reflection; her granddaughter of about 20 with long black hair leans in beside her, smiling at the "
            "mirror too. The grandmother is seen in three-quarter view.", ha=ha, who="grandmother"))
        out[f"x13{ha}"] = ("w", *home(
            "The target image is a warm photograph of an elderly man and his daughter chatting on a park bench.",
            "An elderly Taiwanese man in his 70s with short gray hair and a light jacket and his daughter in her early 40s sit on a wooden park "
            "bench under autumn trees, chatting and laughing together in warm afternoon sunlight, the background softly blurred.",
            ha=ha, who="elderly man"))
        out[f"x14{ha}"] = ("w", *home(
            "The target image is a warm photograph of a grandmother and her granddaughter waving together during a video call at home.",
            "An elderly Taiwanese woman in her 70s with short gray hair and her granddaughter of about 12 sit side by side at a table at home, "
            "smiling and waving together during a video call on a tablet propped on the table; the tablet's screen faces away from the camera "
            "and its back is plain. Potted plants and soft window light.", ha=ha, who="grandmother"))
        out[f"x17{ha}"] = ("w", *home(
            "The target image is a warm photograph of a daughter helping her father go through some documents at the dining table.",
            "At a home dining table, a Taiwanese woman in her 40s helps her father in his 70s with short gray hair and a cardigan go through a few "
            "documents that show only faint blank lines and empty boxes, pointing with a pen; both smile.", ha=ha, who="father"))
        out[f"i04{ha}"] = ("w", *home(
            "The target image is a warm family photograph of three generations chatting over tea in a bright living room.",
            "In a bright Taiwanese apartment living room, a grandfather in his 70s with gray hair and a cardigan laughs heartily while chatting "
            "with his son, his daughter-in-law and their two young children around a low wooden table with a pot of tea, small teacups and a "
            "plate of sliced oranges. Everyone faces each other, engaged and happy.", ha=ha, who="grandfather"))
        out[f"p01{ha}"] = ("w", *home(
            "The target image is a warm photograph of a grandmother and her granddaughter looking at a phone together on a sofa.",
            "Morning at home on a light fabric sofa by a bright window, with a cup of tea on the side table. An elderly Taiwanese woman in her "
            "early 70s with short neat gray hair and a soft lilac cardigan holds a plain black smartphone in both hands at chest height, "
            "listening closely with a delighted, focused smile, its screen facing her; her granddaughter of about 20 with long black hair and a "
            "cream sweater sits close beside her, leaning in to look at the phone and cheering her on. " + PHONE, ha=ha, who="grandmother"))
        out[f"p02{ha}"] = ("w", *home(
            "The target image is a warm photograph of a grandfather and his young granddaughter laughing over a phone on a sofa.",
            "A bright Taiwanese apartment living room with a fabric sofa and soft window light. An elderly Taiwanese man in his 70s with neat gray "
            "hair and a light gray cardigan sits on the sofa holding a plain black smartphone, its screen facing him; his granddaughter of about "
            "10 with black hair in a ponytail and a yellow sweater sits close beside him, leaning on his shoulder and looking at the phone with "
            "him, both laughing happily. " + PHONE, ha=ha, who="grandfather"))
        out[f"p03{ha}"] = ("w", *home(
            "The target image is a warm photograph of a father and his adult son at a breakfast table.",
            "Early morning at a small wooden dining table by a sunny window in a Taiwanese apartment, with a cup of tea and a small plate of "
            "steamed buns. An elderly Taiwanese man in his late 60s with short gray hair and a navy polo shirt holds a plain black smartphone in "
            "one hand at chest height, its screen facing him, listening with a calm, pleased smile as part of his daily routine; his son in his "
            "early 40s, in a light blue shirt, sits across the corner of the table with a cup of coffee, smiling at him. " + PHONE,
            ha=ha, who="father"))
    # 店長、不戴助聽器
    for k in ("w01", "w03", "w05", "x12", "x16", "i03", "p04", "p05"):
        imgs, prompt = h3o.SHOTS[k]
        imgs = [{h3o.MGR_FRONT: FRONT, h3o.MGR_34R: R34, h3o.MGR_34L: L34}.get(p, p) for p in imgs]
        prompt = prompt.replace(h3o.MGR_REL, MGR_REL).replace(h3o.SKIN, SKIN5)
        assert SKIN5 in prompt and "about 30" not in prompt, k
        out[k] = ("m", imgs, prompt)
    out["x05"] = ("m", *mgr([R34, RECEPT], "rec",
        "The target image shows <Subject 1> at the reception counter of <Subject 2> carefully cleaning a small hearing aid.",
        ["She stands behind the white counter in the right third of the frame and gently wipes a small beige behind-the-ear hearing aid with a "
         "soft white cloth, holding it between her fingertips, with a small soft brush and an open plain white drying box on the counter; she "
         "looks up at the camera with a warm smile. The left half of the frame is the softly blurred reception area with open space. She is the "
         "only person in the picture."], wide=False, elder=False))
    out["x03"] = ("n", *home(
        "The target image shows an elderly man taking a hearing test inside a sound booth while his daughter watches from the open door.",
        "Inside the small sound booth, an elderly Taiwanese man in his 70s with neat gray hair and a light cardigan sits on the gray chair wearing "
        "plain gray test headphones, raising his right hand with a calm, gentle smile; just outside the open booth door, his daughter in her early "
        "40s stands watching him with an encouraging smile.",
        ref=BOOTH, ref_def="The small sound-proof hearing test booth in <Picture 1> is <Subject 1>.",
        ref_rel="<Subject 1> serves as a reference for the booth, its gray chair, walls and open door; the camera angle may vary."))
    out["x10"] = ("n", *home(
        "The target image is a warm photograph of a grandfather cleaning his hearing aid at the dining table while his grandson watches.",
        "At a dining table at home, an elderly Taiwanese man in his 70s with gray hair, reading glasses and a cardigan carefully wipes a small "
        "beige hearing aid with a soft cloth, a small round drying box open beside him; his grandson of about 16 sits next to him, watching and "
        "smiling. Nobody is wearing a hearing aid at this moment.",
        ref=RIC_PNG, ref_def="The small beige behind-the-ear hearing aid in <Picture 1> is <Subject 1>.",
        ref_rel="<Subject 1> supplies the exact shape and beige color of the hearing aid he is cleaning."))
    # x05 用了 SKIN5（mgr()）但 x03、x10 沒有店長
    return out


W8 = {"s": 50, "w": 48, "m": 46, "n": 44}


def jobs(only=None):
    for k, (kind, imgs, prompt) in shots().items():
        base = k[:3]
        if only and base not in only and k not in only:
            continue
        seeds = "abcd" if k == "x04" else "ab"
        for ab in seeds:
            yield f"h3v5_{k}_{ab}", imgs, prompt, SEEDS[ab], W8[kind]


def main():
    dry = "--dry" in sys.argv
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    n = 0
    for i, (jid, imgs, prompt, seed, w8) in enumerate(jobs(only)):
        for p in imgs:
            assert os.path.exists(p), p
        assert "<Picture 1>" in prompt and "<Subject 1>" in prompt, jid
        nsub = prompt.count("<Picture ")
        j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": seed, "weight": w8, "image_paths": imgs, "prompt": prompt,
             "width": SIZE[0], "height": SIZE[1], "requires": REQ, "note": "11-22 H3 第 5 輪：全部 H3、店長皮膚加強、x04 斜線、助聽器照真人戴法"}
        f = f"{Q}/986{i:02d}h_{jid}.json"
        if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
            continue
        n += 1
        if dry:
            print(os.path.basename(f), w8, len(imgs), nsub, len(prompt))
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
