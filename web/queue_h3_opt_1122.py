"""11-22 08:4x john：「我依然看好H3，請單獨用更佳優化的提示給H3，可以立即使用顯卡」＋「店長臉上仍有細紋」。
第 1、2 輪是把 FLUX.2 的提示詞直接丟給 H3。這輪照 H3 官方提示詞擴寫（MiniMax-H3-Image-PE，ComfyUI 範例
image_minimax_h3_image_edit 的系統提示）訓練時用的格式重寫：
  1. 先定義參考元素：「The woman … in <Picture 1> is <Subject 1>.」（參考圖標記要寫成 <Picture N>）
  2. 一句「The target image …」總覽，再給每個 Subject 一句保留關係（partially preserved／attribute transfer／weak reference）
  3. 最後只描述新的內容（姿勢、其他人、構圖、光線、皮膚），全部正面描述、不寫否定句（cfg 1 沒有負面提示）
細紋對策（第 2 輪有效的再加強）：約 30 歲、眼下和眼尾「平滑緊緻」、溫柔的淺笑（大笑會擠出魚尾紋和法令紋）、
眼睛睜開放鬆、正面大面積柔光、對焦在眼睛。
戴助聽器的兩個鏡頭（x07、i02）改成耳內式（john：「真的不行就換耳內式」）：形狀照 ha_ite.png、顏色改膚色，已經戴好在耳窩裡。
畫布 2752×1536（4MP，H3 有效範圍下限）；w01 另外試 8MP、16MP 看解析度對皮膚的影響。
H3 授權：公開的圖要標示機器生成（john 知道，上線前由他決定）。
用法：python3 queue_h3_opt_1122.py [--dry] [--only w01,x07]"""
import glob
import json
import os
import sys

from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
R = "/home/john/studio/series/drama01/assets/refs"
# 09:1x 發現 canon 參考圖本身眼下有細紋 → 改用官網專用的平滑參考圖（queue_mgr_ref_1122.py 做的，挑好放 refs_mgr_1122/）
MR = "/home/john/studio/web/refs_mgr_1122"
MGR_FRONT = f"{MR}/mgr_front_a.png" if os.path.exists(f"{MR}/mgr_front_a.png") else f"{R}/manager/canon/ch_mgr_front_a.png"
MGR_34R = f"{MR}/mgr_34r.png" if os.path.exists(f"{MR}/mgr_34r.png") else f"{R}/manager/canon/ch_mgr_34r.png"
MGR_34L = f"{MR}/mgr_34l.png" if os.path.exists(f"{MR}/mgr_34l.png") else f"{R}/manager/canon/ch_mgr_34l.png"
FITTING = f"{R}/store_interior/in_fitting.jpg"
AUDIO = f"{R}/store_interior/in_audiometer.jpg"
RECEPT = f"{R}/store_interior/in_reception.jpg"
RIC = f"{R}/products/ha_ric_beige.png"
ITE = f"{R}/products/ha_ite.png"

# ── 共用句子 ──────────────────────────────────────────────
MGR = "The woman with short glossy black hair just below the jawline and side-swept bangs in <Picture {n}> is <Subject 1>."
MGR_REL = ("<Subject 1> is partially preserved; her facial identity, face shape, eye shape, nose, lips and hairstyle remain, "
           "while her skin, clothing, pose, expression, lighting and setting change.")
ROOM = {
    "fit": ("The small consultation room with white walls, an L-shaped white desk with a red lower panel, a small window into the sound booth "
            "and red-and-white egg chairs in <Picture {n}> is <Subject 2>.",
            "<Subject 2> serves as a weak reference for the setting; its white walls, red accents, egg chairs and booth window stay recognizable "
            "while the camera angle and arrangement may vary."),
    "aud": ("The hearing test desk beside a sound booth window in <Picture {n}> is <Subject 2>.",
            "<Subject 2> serves as a weak reference for the setting; its desk, booth window and bright clinical feel stay recognizable "
            "while the camera angle and arrangement may vary."),
    "rec": ("The shop reception area with a red feature wall behind a white angled counter in <Picture {n}> is <Subject 2>.",
            "<Subject 2> serves as a weak reference for the setting; its red feature wall, white angled counter and gray striped carpet stay "
            "recognizable while the camera angle may vary, and the red wall behind the people is rendered as a smooth, deeply blurred plain red surface."),
}
SKIN = ("<Subject 1> wears a crisp, perfectly plain, well-fitted white lab coat over a navy blue top. She looks about 30 years old, with smooth, "
        "firm, even and luminous skin: the skin under her eyes and at the outer corners of her eyes is perfectly smooth and taut, her cheeks are "
        "smooth and softly full, and the skin beside her nose and mouth stays smooth while she smiles. Her smile is gentle and soft, her lips "
        "softly curved, her eyes open, bright and relaxed. A large soft frontal light at eye level wraps her face evenly, like a premium skincare "
        "advertisement, giving her a satin-matte, softly glowing complexion, with crisp focus on her eyes.")
STYLE = ("The photograph is a wide 16:9 banner for a hearing clinic website: professional commercial healthcare photography, bright, clean and warm, "
         "soft diffused light, 85mm lens, shallow depth of field with a softly blurred background, natural true-to-life colors.")
WIDE = "The people stand in the right half of the frame, and the left third is a calm, softly blurred part of the room with open space."
HANDS = "Every person shows natural hands with five fingers, each hand clearly connected to its own sleeve."
CLEAN = "All surfaces, papers, screens and clothing in the scene are plain, with smooth blank areas where text would be."
ELDER_SKIN = "The elderly person and the family members look healthy and well cared for, with clean, even, softly lit skin."


def shot(defs, overview, rels, details):
    return " ".join(defs + [overview] + rels + details)


def mgr_shot(mgr_pic, room, room_pic, overview, details, extra_defs=(), extra_rels=()):
    rd, rr = ROOM[room]
    return shot([MGR.format(n=mgr_pic), rd.format(n=room_pic), *extra_defs], overview, [MGR_REL, rr, *extra_rels],
                [*details, SKIN, STYLE, HANDS, CLEAN])


ITE_DEF = "The molded in-the-ear hearing aid shell in <Picture {n}> is <Subject 3>."
ITE_REL = ("<Subject 3> supplies only the compact molded shape of the tiny hearing aid worn inside the elderly person's ear; its color changes "
           "from dark gray to a soft skin-tone beige that matches the ear, so it looks discreet and nearly invisible.")
RIC_DEF = "The small beige behind-the-ear hearing aid in <Picture {n}> is <Subject 3>."

SHOTS = {
    "w01": ([MGR_FRONT, FITTING], mgr_shot(1, "fit", 2,
            "The target image shows <Subject 1> standing alone in <Subject 2>, facing the camera with her arms loosely folded, in a waist-up portrait.",
            ["She stands in the right third of the frame with her arms folded loosely across her chest and her head tilted very slightly, "
             "with a warm, confident and approachable presence; the left half of the frame is the softly blurred consultation room with open space. "
             "She is the only person in the picture."])),
    "w03": ([MGR_34R, FITTING, RIC], mgr_shot(1, "fit", 2,
            "The target image shows <Subject 1> in <Subject 2> holding up a small beige hearing aid to show it to the camera, in a waist-up shot.",
            ["She stands in the right third of the frame facing the camera, holding the small beige hearing aid between her thumb and index finger "
             "at shoulder height, her other hand open and palm up just below it; the left half of the frame is the softly blurred consultation room "
             "with open space. She is the only person in the picture."],
            extra_defs=[RIC_DEF.format(n=3)],
            extra_rels=["<Subject 3> supplies the exact shape and beige color of the hearing aid she holds."])),
    "w05": ([MGR_34R, AUDIO], mgr_shot(1, "aud", 2,
            "The target image shows <Subject 1> standing beside the sound booth window of <Subject 2> holding a pair of hearing test headphones, in a waist-up shot.",
            ["She stands in the right third of the frame smiling at the camera, holding a simple pair of plain gray over-ear hearing test headphones "
             "in front of her chest with both hands: one thin black headband and two round gray ear cushions with smooth blank surfaces. "
             "The left half of the frame is the softly blurred test room with open space. She is the only person in the picture."])),
    "x04": ([MGR_34L, AUDIO], mgr_shot(1, "aud", 2,
            "The target image shows <Subject 1> seated at the hearing test desk of <Subject 2> running a hearing test for an elderly man in the booth while his daughter watches.",
            ["<Subject 1> sits at the desk on the right side of the frame, one hand resting on the plain test console, looking up at the camera "
             "with a reassuring smile. Through the small booth window behind her, an elderly Taiwanese man in his 70s wearing plain headphones "
             "sits calmly, softly out of focus. His daughter, a Taiwanese woman in her early 40s with shoulder-length dark hair and a beige sweater, "
             "sits on a chair beside the desk watching the window with a hopeful smile. The picture contains exactly one elderly person. "
             + WIDE, ELDER_SKIN])),
    "x05": ([f"{'/mnt/hdd/studio/output/20261119/web2_x05_f/f_00001_.png'}", MGR_34R], shot(
            ["The woman in the white lab coat standing in front of the reception counter in <Picture 1>, holding a small beige hearing aid and a white cloth, is <Subject 1>.",
             "The reception area behind her in <Picture 1>, with the red wall, clock, corridor, counter and plant, is <Subject 2>.",
             "The face of the woman with short glossy black hair in <Picture 2> is <Subject 3>.",
             "The framing and camera position of <Picture 1> are <Subject 4>."],
            "The target image is <Picture 1> with the woman's face replaced by the face of <Subject 3>, rendered with smooth, youthful, softly lit skin.",
            ["<Subject 1> is partially preserved; her pose, hands, the hearing aid and cloth she holds, her hair length, lab coat and position remain, "
             "while her face changes.",
             "<Subject 2> is fully preserved.",
             "<Subject 3> supplies the facial identity, face shape, eyes, nose and lips transferred onto <Subject 1>.",
             "<Subject 4> is fully preserved."],
            ["Her new face looks about 30 years old, with smooth, firm, even and luminous skin: the skin under her eyes and at the outer corners of her "
             "eyes is perfectly smooth and taut, her cheeks are smooth and softly full, and the skin beside her nose and mouth stays smooth. "
             "She has a gentle, soft smile with relaxed, bright eyes. Soft, even frontal light wraps her face like a premium skincare advertisement, "
             "giving a satin-matte, softly glowing complexion, blending naturally with the existing lighting of the scene."])),
    "x07": ([MGR_34R, FITTING, ITE], mgr_shot(1, "fit", 2,
            "The target image shows <Subject 1> in <Subject 2> checking the fit of a tiny in-the-ear hearing aid worn by an elderly man, while his daughter stands behind him.",
            ["An elderly Taiwanese man in his 70s with short gray hair and a gray checked shirt sits in a red-and-white egg chair near the center-right "
             "of the frame, smiling, his right ear turned toward the camera. He already wears the tiny skin-tone hearing aid snugly inside the bowl of "
             "his right ear, just in front of the ear canal; the area around and behind his ear is clear and natural. <Subject 1> stands beside him, "
             "leaning in, and lightly touches the outer rim of his ear with one fingertip to check the fit, her other hand resting on the back of the "
             "chair. His daughter, a Taiwanese woman in her early 40s with shoulder-length dark hair and a soft gray sweater, stands behind the chair "
             "with both hands resting on his shoulders, smiling. All three faces are fully inside the frame. The picture contains exactly one "
             "elderly person, and he is the only person wearing a hearing aid. " + WIDE, ELDER_SKIN],
            extra_defs=[ITE_DEF.format(n=3)], extra_rels=[ITE_REL])),
    "x12": ([MGR_FRONT, RECEPT], mgr_shot(1, "rec", 2,
            "The target image shows <Subject 1> behind the white reception counter of <Subject 2> taking a booking on the phone.",
            ["She stands behind the counter in the right third of the frame with a warm smile, holding a slim plain cordless phone to her ear with one "
             "hand, while her other hand rests lightly on a closed appointment book with a plain cover lying on the counter. The left half of the frame "
             "is the softly blurred reception area with open space. She is the only person in the picture."])),
    "x16": ([MGR_FRONT, RECEPT], mgr_shot(1, "rec", 2,
            "The target image shows <Subject 1> behind the reception counter of <Subject 2> explaining an application form to an elderly woman and her son.",
            ["<Subject 1> stands behind the white counter, leaning forward slightly and pointing gently at a form on the counter. An elderly Taiwanese "
             "woman in her 70s with short gray hair and her son in his early 40s stand together in front of the counter, seen from the side, smiling; "
             "the son holds the form so his mother can see it. The form shows only faint blank lines and empty boxes. <Subject 1> is the only person "
             "behind the counter, and the picture contains exactly one elderly person. " + WIDE, ELDER_SKIN])),
    "i02": ([MGR_34R, ITE], shot(
            [MGR.format(n=1), ITE_DEF.format(n=2).replace("<Subject 3>", "<Subject 2>")],
            "The target image shows <Subject 1> on a home visit in a cozy Taiwanese living room, checking a tiny in-the-ear hearing aid worn by an elderly woman sitting between her and her granddaughter.",
            [MGR_REL, ITE_REL.replace("<Subject 3>", "<Subject 2>")],
            ["In a tidy, cozy Taiwanese apartment living room in warm afternoon window light, an elderly Taiwanese woman in her 70s with short gray hair "
             "and a soft lilac cardigan sits on a fabric sofa, smiling, her right ear turned toward the camera. She already wears the tiny skin-tone "
             "hearing aid snugly inside the bowl of her right ear; the area around and behind her ear is clear and natural. Her granddaughter of about "
             "10 sits close beside her on one side, smiling, and <Subject 1> sits on her other side, leaning in and lightly touching the outer rim of "
             "her ear with one fingertip. A small plain white carrying case rests on the coffee table. All three faces are fully inside the frame. "
             "The picture contains exactly one elderly person, and she is the only person wearing a hearing aid. "
             "The people are in the right half of the frame, and the left third is a calm, softly blurred part of the room with open space.",
             ELDER_SKIN, SKIN,
             "The photograph is a wide 16:9 banner for a hearing clinic website: warm lifestyle photography, soft natural window light, 50mm lens, "
             "natural true-to-life colors, crisp focus on the faces.", HANDS, CLEAN])),
    "i03": ([MGR_FRONT, RECEPT], mgr_shot(1, "rec", 2,
            "The target image shows <Subject 1> behind the reception counter of <Subject 2> welcoming an elderly man and his daughter with a cup of warm water.",
            ["<Subject 1> stands behind the white counter and leans forward with a warm smile, handing a plain white paper cup of warm water across the "
             "counter to an elderly Taiwanese man in his 70s, who stands with his daughter in her early 40s in front of the counter, both seen from the "
             "side and smiling. <Subject 1> is the only person behind the counter, and the picture contains exactly one elderly person. " + WIDE,
             ELDER_SKIN])),
    "p04": ([MGR_34R, RECEPT], mgr_shot(1, "rec", 2,
            "The target image shows <Subject 1> behind the reception counter of <Subject 2> helping an elderly woman set up her phone while her daughter looks on.",
            ["<Subject 1> stands behind the white counter and leans forward with a patient smile, pointing gently toward a plain black smartphone held "
             "by an elderly Taiwanese woman in her 70s with short gray hair and a soft beige blouse, who stands in front of the counter, seen from the "
             "side, smiling as she learns. The phone's screen faces the two women, and its back is plain matte black. Her daughter in her early 40s "
             "stands beside her with one hand on her mother's back, smiling. <Subject 1> is the only person behind the counter, and the picture "
             "contains exactly one elderly person. " + WIDE, ELDER_SKIN])),
    "p05": ([MGR_34R, RECEPT], mgr_shot(1, "rec", 2,
            "The target image shows <Subject 1> behind the reception counter of <Subject 2> handing a small gift bag to a delighted elderly man as his granddaughter claps.",
            ["<Subject 1> stands behind the white counter and, with a bright gentle smile, hands a small plain kraft-paper gift bag with rope handles "
             "across the counter to a delighted elderly Taiwanese man in his 70s with neat gray hair and a light blue shirt, who stands in front of the "
             "counter, seen from the side, reaching out with both hands to receive it. His granddaughter of about 20 stands beside him, smiling and "
             "clapping softly. <Subject 1> is the only person behind the counter, and the picture contains exactly one elderly person. " + WIDE,
             ELDER_SKIN])),
}
SEEDS = {"a": 7101, "b": 8202}
TAG = "r" if os.path.isdir(MR) else ""        # r＝用新參考圖重排的那一批
SIZES = {"4mp": (2752, 1536), "8mp": (3840, 2176), "16mp": (5472, 3072)}


def jobs(only=None):
    out = []
    for ab, w8 in (("a", 28), ("b", 26)):
        for k, (imgs, prompt) in SHOTS.items():
            if only and k not in only:
                continue
            out.append((f"h3o{TAG}_{k}_{ab}", imgs, prompt, SEEDS[ab], SIZES["4mp"], w8))
    if not only or "w01" in only:              # 解析度測試：w01 同種子 8MP、16MP
        imgs, prompt = SHOTS["w01"]
        out.append((f"h3o{TAG}_w01_a8", imgs, prompt, SEEDS["a"], SIZES["8mp"], 27))
        out.append((f"h3o{TAG}_w01_a16", imgs, prompt, SEEDS["a"], SIZES["16mp"], 25))
    return out


def main():
    dry = "--dry" in sys.argv
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    n = 0
    for i, (jid, imgs, prompt, seed, (w, h), w8) in enumerate(jobs(only)):
        for p in imgs:
            assert os.path.exists(p), p
        assert prompt.count("<Subject 1>") >= 2 and "Picture 1" in prompt, jid
        j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": seed, "weight": w8, "image_paths": imgs, "prompt": prompt,
             "width": w, "height": h, "requires": REQ, "note": "11-22 H3 照官方 PE 格式重寫提示詞（細紋對策加強；戴助聽器改耳內式）"}
        f = f"{Q}/977{i:02d}h_{jid}.json"
        if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
            continue
        n += 1
        if dry:
            print(os.path.basename(f), seed, w, h, len(prompt))
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
