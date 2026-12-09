"""11-21 john 新規則 → 官網照＋活動照重拍（全部 FLUX.2 [dev]，1600×900；幫長輩戴助聽器的兩張另加 Qwen-Image-2.1）。
john 11-21 08:3x：「2.x05用現在官網的背景和人物重拍。3.所有店長照以後都不要細紋。另外，老人都要有年輕人陪伴出現，不要同時2個老人。」
john 11-21 08:3x：「前一批活動用的照片中，所有佩帶「耳背型助聽器」的方式都戴反了，助聽器應該在耳朵背後，而不是靠近臉頰。也要排入重拍」
- 店長：不要細紋（MGR_SKIN）。
- 長輩：一定有年輕家人陪（女兒／兒子／孫子女），畫面只有一位長輩。
- 耳背型助聽器：機身藏在耳朵後上方、只露一小塊，耳朵前面什麼都沒有（BTE）。11-17 經驗：給模型看配戴參考照會抄白髮、畫成 C 形掛鉤 → 只用文字。
排序（水冷卡先挑 weight 大的）：每張先做第一版（weight 40），全部做完再做第二版（30），Qwen 版最後（20）；早上排的 web5 x12／w05 改 50 最先。
官網 web6_<鏡頭>_f2d_a/b、活動 promo3_<p0X>_f2d_a/b。用法：python3 queue_web6_1121.py [--dry]"""
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
R = "/home/john/studio/series/drama01/assets/refs"
MF, M34R, M34L = (f"{R}/manager/canon/{n}.png" for n in ("ch_mgr_front_a", "ch_mgr_34r", "ch_mgr_34l"))
HA = f"{R}/products/ha_ric_beige.png"
IN = {n: f"{R}/store_interior/in_{n}.jpg" for n in ("reception", "fitting", "audiometer", "booth")}
X05_NOW = "/mnt/hdd/studio/output/20261119/web2_x05_f/f_00001_.png"    # 現在官網的 x05（背景、人物、姿勢照這張）

MGR = ("Picture 1 shows the woman in the white doctor's lab coat (a beautiful, bright and energetic Taiwanese woman of 35 who looks young: "
       "slim face, smooth fair skin, light natural makeup, lively eyes, short black hair just below the jawline with side-swept bangs "
       "tucked behind her ears, no name tag).")
SCENE = {
    "reception": "the reception area of her hearing aid shop: a red feature wall behind a white angled counter, white side walls, gray striped carpet; the logo on the red wall is far out of focus and unreadable.",
    "fitting": "the small bright consultation room of her hearing aid shop: white walls, an L-shaped white desk with a red lower panel, a small window into the sound booth, red-and-white egg chairs, gray striped carpet.",
    "audiometer": "the hearing test desk next to the sound booth window in her shop.",
    "booth": "the small sound-proof hearing test booth of a hearing aid shop.",
}
COMP1 = "Composition for a wide website banner: she is in the right third of the frame; the left half is calm, softly blurred background with open space."
COMPN = "Composition for a wide website banner: the people are in the right half of the frame; the left third is a calm, softly blurred part of the scene with open space."
ONLY = "She is the only staff member in the shop."
COAT = "Her crisp, well-fitted white lab coat is completely plain, with nothing printed, sewn or embroidered on it, worn over a navy blue top."
CLINIC = ("Professional commercial healthcare photography for a clinic website: bright, clean and warm, soft diffused light, 85mm lens, "
          "shallow depth of field so the background is softly blurred, natural true-to-life colors, crisp focus on the faces.")
HOME = "Warm lifestyle photography, soft natural window light, 50mm lens, natural true-to-life colors, crisp focus on the faces."
SKIN = ("Everyone looks fresh and healthy, with natural, realistic skin: real skin texture with fine pores, a soft matte finish with no oily "
        "shine and no plastic or airbrushed look, soft flattering light on the faces: no age spots, no freckles, no blemishes, no deep wrinkles, no eye bags.")
MGR_SKIN = ("The woman in the lab coat looks youthful with no fine lines at all: no crow's feet, no under-eye lines, no smile lines, no eye bags; "
            "a soft relaxed smile that does not crease her eyes; soft natural matte skin with fine pores, no shine.")
HANDS = "Each person has exactly two hands and two arms, each hand clearly connected to its own sleeve."
ONE_ELDER = "There is only one elderly person in the picture."
TAIL_C = "Elegant, confident and approachable, like a model in a premium medical clinic advertisement. No posters, no brand names, no logos, no prices, no watermark. No readable text anywhere."
TAIL_H = "No posters, no calendars, no brand names, no logos, no watermark. No readable text anywhere."


def bte(who, pron):
    return (f"{who} wears a tiny skin-colored behind-the-ear hearing aid the correct way: the hearing aid body is tucked behind the upper part "
            f"of {pron} ear, hidden in the groove between the back of the ear and the head, so only a small sliver of it peeks out above and "
            f"behind the ear; a nearly invisible thin clear wire goes over the top of the ear into the ear canal. Nothing at all is in front of "
            f"{pron} ear: no device on the cheek, the temple or the front of the ear, no earphones, no hooks. Nobody else wears a hearing aid.")


def fit(elder, pron):
    return (f"Seen from slightly behind {elder}'s shoulder so that {pron} right ear faces the camera, the woman in the lab coat gently hooks the "
            f"small hearing aid from Picture 2 over the top of {elder}'s right ear so that its body rests BEHIND the ear, hidden between the ear "
            f"and the head (on {elder}'s ear, not her own); nothing is in front of the ear or on the cheek.")


def clinic(refs_scene, action, single=True):
    pic2 = f"Picture 2 is {SCENE[refs_scene]}"
    return " ".join([MGR, pic2, action, COMP1 if single else COMPN, ONLY, COAT, CLINIC, SKIN, MGR_SKIN, HANDS, TAIL_C])


W01 = ("She stands in front of this consultation room facing the camera, arms folded loosely across her chest, a warm confident smile, "
       "head tilted very slightly; waist-up shot.")
W03 = ("She stands in her shop facing the camera, holding a small beige hearing aid like Picture 3 between her thumb and index finger at "
       "shoulder height to show it, her other hand open and palm up below it, a warm smile; waist-up shot.")

JOBS = {
    # ── 官網 ──
    "w01": ([MF, IN["fitting"]], 55, clinic("fitting", W01)),
    "w03": ([M34R, IN["fitting"], HA], 66, clinic("fitting", W03).replace(
        "Picture 2 is the small", "Picture 3 is a small beige hearing aid. Picture 2 is the small")),
    "x05": ([M34R, X05_NOW], 66, " ".join([
        MGR, "Picture 2 is a photo of her at the reception counter of her hearing aid shop. Recreate Picture 2: the same background (red "
        "feature wall with the shop logo far out of focus and unreadable, white angled counter, potted plant), the same framing and the same "
        "pose: she stands behind the counter facing the camera with a warm smile, holding a small beige hearing aid in one hand and a soft "
        "white cleaning cloth in the other at chest height, about to clean it. Use the face of the woman in Picture 1, not the face in Picture 2.",
        COMP1, ONLY, COAT, CLINIC, SKIN, MGR_SKIN, HANDS, TAIL_C])),
    "x04": ([M34L, IN["audiometer"]], 66, clinic("audiometer",
            "She sits at this desk operating the hearing test machine, looking up at the camera with a reassuring smile; through the small "
            "booth window behind her, an elderly Taiwanese man in his 70s wearing headphones is softly visible. His daughter, a Taiwanese woman "
            "in her early 40s (shoulder-length dark hair, beige sweater), sits on a chair beside the desk watching the window with a hopeful "
            "smile. " + ONE_ELDER, single=False)),
    "i02": ([M34R, HA], 55, " ".join([
        MGR, "Picture 2 is a small beige hearing aid. Home visit: in a cozy, tidy Taiwanese apartment living room in warm afternoon light, an "
        "elderly Taiwanese woman in her 70s (short gray hair, soft lilac cardigan) sits on a fabric sofa, her granddaughter of about 10 sits "
        "close beside her smiling, and the woman in the lab coat sits on her other side. " + fit("the elderly woman", "her") +
        " Everyone smiles. A small white carrying case on the coffee table. " + ONE_ELDER,
        COMPN, ONLY, COAT, HOME, SKIN, MGR_SKIN, HANDS, TAIL_H])),
    "i03": ([MF, IN["reception"]], 66, clinic("reception",
            "She stands behind the white reception counter and leans forward with a warm smile to greet an elderly Taiwanese man in his 70s "
            "and his daughter in her early 40s, who stand together at the counter, seen from the side and smiling, as she hands him a paper cup "
            "of warm water. She is the only person behind the counter. " + ONE_ELDER, single=False)),
    "x16": ([MF, IN["reception"]], 66, clinic("reception",
            "She stands behind the white reception counter explaining a subsidy application form (only blank lines and boxes, no readable "
            "text) to an elderly Taiwanese woman in her 70s and her son in his early 40s, who stand together at the counter, seen from the side; "
            "the son holds the form so his mother can see it, all smiling. She is the only person behind the counter. " + ONE_ELDER, single=False)),
    "x07": ([M34R, HA, IN["fitting"]], 11, " ".join([
        MGR, "Picture 2 is a small beige hearing aid. Picture 3 is " + SCENE["fitting"] + " In this room an elderly Taiwanese man in his 70s "
        "sits in a red-and-white egg chair; his daughter in her early 40s stands beside the chair with a hand on his shoulder, smiling; the "
        "woman in the lab coat stands on his other side. " + fit("the elderly man", "his") + " Everyone smiles. " + ONE_ELDER,
        COMPN, ONLY, COAT, CLINIC, SKIN, MGR_SKIN, HANDS, TAIL_C])),
    "x03": ([IN["booth"]], 66, " ".join([
        "Picture 1 is " + SCENE["booth"] + " Inside this booth an elderly Taiwanese man in his 70s (neat gray hair, light cardigan) sits on "
        "the gray chair wearing hearing test headphones, raising his right hand with a calm, gentle smile, as in a hearing test. Just outside "
        "the open booth door, his daughter in her early 40s stands watching him with an encouraging smile. " + ONE_ELDER,
        COMPN, HOME, SKIN, HANDS, TAIL_H])),
    "x08": ([HA], 11, " ".join([
        "Picture 1 is a small beige hearing aid. An elderly Taiwanese woman in her 70s (short gray hair, soft lilac cardigan) sits by a "
        "bright window at home holding a small hand mirror, smiling at her reflection; her granddaughter of about 20 (long black hair) sits "
        "close beside her, leaning in and smiling at the mirror too. " + bte("The elderly woman", "her") + " " + ONE_ELDER,
        COMPN, HOME, SKIN, HANDS, TAIL_H])),
    "x10": ([HA], 66, " ".join([
        "Picture 1 is a small beige hearing aid. At a dining table at home, an elderly Taiwanese man in his 70s (gray hair, reading glasses, "
        "cardigan) carefully wipes a small beige hearing aid like Picture 1 with a soft cloth, a small round drying box open beside him; his "
        "grandson of about 16 sits next to him, watching and smiling. Nobody is wearing a hearing aid at this moment. " + ONE_ELDER,
        COMPN, HOME, SKIN, HANDS, TAIL_H])),
    "x13": ([HA], 66, " ".join([
        "Picture 1 is a small beige hearing aid. An elderly Taiwanese man in his 70s and his daughter in her early 40s sit on a wooden park "
        "bench under autumn trees, chatting and laughing together in warm afternoon sunlight. " + bte("The elderly man", "his") + " " + ONE_ELDER,
        COMPN, HOME, SKIN, HANDS, TAIL_H])),
    "x14": ([HA], 66, " ".join([
        "Picture 1 is a small beige hearing aid. At home, an elderly Taiwanese woman in her 70s and her granddaughter of about 12 sit side by "
        "side at the table, smiling and waving together during a video call on a tablet propped on the table (the screen faces away from the "
        "camera); potted plants and soft window light. " + bte("The elderly woman", "her") + " " + ONE_ELDER,
        COMPN, HOME, SKIN, HANDS, TAIL_H])),
    "x17": ([HA], 66, " ".join([
        "Picture 1 is a small beige hearing aid. At a home dining table, a Taiwanese woman in her 40s helps her father in his 70s go through a "
        "few documents (blank lines and boxes only, no readable text), pointing with a pen; both smile. " + bte("The father", "his") + " " + ONE_ELDER,
        COMPN, HOME, SKIN, HANDS, TAIL_H])),
    "i04": ([HA], 55, " ".join([
        "Picture 1 is a small beige hearing aid. A warm family moment in a bright Taiwanese apartment living room: a grandfather in his 70s "
        "(gray hair, cardigan) laughs heartily while chatting with his son, daughter-in-law and two grandchildren around a low wooden table "
        "with a pot of tea, small teacups and a plate of sliced oranges. Everyone faces each other, engaged and happy. " +
        bte("Only the grandfather", "his") + " " + ONE_ELDER,
        "Composition for a wide website banner: the family is in the right two-thirds of the frame; the left third is a calm, softly blurred part of the room with open space.",
        HOME, SKIN, HANDS, TAIL_H])),
    # ── 活動照（集點活動 p01～p05；照 promo_p01_f／p02_k／p03_f、promo2_p04_s3／p05_s3 的情境） ──
    "p01": ([HA], 66, " ".join([
        "Picture 1 is a small beige hearing aid. Morning at home: an elderly Taiwanese woman in her early 70s (short neat gray hair, soft lilac "
        "cardigan, kind face) sits on a light fabric sofa by a bright window, listening closely to her phone with a delighted, focused smile, "
        "as if she just got an answer right in a little listening game; her granddaughter of about 20 sits close beside her, leaning in to "
        "look at the phone with her and cheering her on. The grandmother holds a plain black smartphone in both hands at chest height; the "
        "screen faces them and cannot be seen by the camera; the back of the phone is plain black with no logo. A cup of tea on the side table. "
        + bte("The grandmother", "her") + " " + ONE_ELDER, COMPN, HOME, SKIN, HANDS, TAIL_H])),
    "p02": ([HA], 11, " ".join([
        "Picture 1 is a small beige hearing aid. A warm moment at home in a bright Taiwanese apartment living room: an elderly Taiwanese man "
        "in his 70s (neat gray hair, light gray cardigan) sits on a sofa holding a plain black smartphone, its screen facing him and not "
        "visible to the camera, its back plain black with no logo; his granddaughter of about 10 (black hair in a ponytail, yellow sweater) "
        "sits close beside him, leaning on his shoulder and looking at his phone screen with him, both laughing happily. "
        + bte("The grandfather", "his") + " " + ONE_ELDER, COMPN, HOME, SKIN, HANDS, TAIL_H])),
    "p03": ([HA], 66, " ".join([
        "Picture 1 is a small beige hearing aid. Early morning at a small wooden dining table by a sunny window in a Taiwanese apartment: an "
        "elderly Taiwanese man in his late 60s (short gray hair, navy polo shirt) sits with a cup of tea and a small plate of steamed buns, "
        "holding a plain black smartphone in one hand at chest height, its screen facing him and not visible to the camera, its back plain "
        "black with no logo, listening with a calm, pleased smile as part of his daily routine; his son in his early 40s sits across the "
        "corner of the table with a cup of coffee, smiling at him. " + bte("The father", "his") + " " + ONE_ELDER,
        COMPN, HOME, SKIN, HANDS, TAIL_H])),
    "p04": ([M34R, IN["reception"]], 505, clinic("reception",
            "She stands behind the white reception counter and leans forward with a warm, patient smile, pointing gently toward the phone "
            "held by an elderly Taiwanese woman in her 70s (short gray hair, soft beige blouse) who stands in front of the counter, seen from "
            "the side, smiling as she learns; her daughter in her early 40s stands beside her, one hand on her mother's back, smiling. The "
            "mother holds a plain black smartphone with its screen facing them and not visible to the camera, its back plain black with no "
            "logo. She is the only person behind the counter. " + ONE_ELDER, single=False)),
    "p05": ([M34R, IN["reception"]], 505, clinic("reception",
            "She stands behind the white reception counter and, with a bright smile, hands a small plain kraft-paper gift bag with rope "
            "handles (no printing, no logo) across the counter to a delighted elderly Taiwanese man in his 70s (neat gray hair, light blue "
            "shirt) who stands in front of the counter, seen from the side, reaching out with both hands to receive it; his granddaughter of "
            "about 20 stands beside him, smiling and clapping softly. She is the only person behind the counter. " + ONE_ELDER, single=False)),
}
QWEN = ("i02", "x07")      # 幫長輩戴助聽器：多人互動，另加一版 Qwen-Image-2.1


def main():
    dry = "--dry" in sys.argv
    n = 0
    for k, (key, (refs, seed, prompt)) in enumerate(JOBS.items()):
        assert len(refs) <= 3 and all(os.path.exists(p) for p in refs), key
        pre = "promo3" if key.startswith("p") else "web6"
        runs = [("edit_flux2dev", "f2d", "a", seed, 40.0, 1600, 900), ("edit_flux2dev", "f2d", "b", seed + 2000, 30.0, 1600, 900)]
        if key in QWEN:
            runs.append(("edit_qwen21", "q21", "a", seed, 20.0, 2752, 1536))
        for kind, tag, ab, sd, wt, w, h in runs:
            j = {"id": f"{pre}_{key}_{tag}_{ab}", "kind": kind, "card": "5717", "seed": sd, "weight": wt,
                 "image_paths": refs, "prompt": prompt, "width": w, "height": h,
                 "note": "11-21 john 新規則重拍：店長不要細紋、長輩要有年輕家人陪（只一位長輩）、耳背型助聽器戴在耳後"}
            f = f"{Q}/972{k:02d}{ab}{tag[0]}_{j['id']}.json"
            n += 1
            if dry:
                print(os.path.basename(f), kind, sd, wt, len(prompt))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
