"""11-24 08:1x john：「FLUX.3 與店長本人比較接近，改用 FLUX.3 作業並撤除網頁上的 AI 相關文字，H3 暫時封存到硬碟」。
官網上線中的 H3 圖（輪播 17 張＋首頁活動 5 張＋公告封面）全部用 FLUX.3 klein 重拍；換完才能撤掉頁尾「本站部分圖片由 AI 生成」
（H3 授權 AUP 12：公開的 H3 圖要標機器生成；FLUX.3 klein 只在法律要求時標）。
- 參考圖只用：店長本人照片（只當參考、不公開）、門市實景照（store_interior，只當參考）、助聽器商品照。**不拿任何 H3 產出當參考**（m01 也不用，孫女寫一般年輕女生）。
- 店長皮膚：11-24 清晨 k3m 測試的霧面底妝＋柔光（不做事後修膚，skinfix／retouch 都不用）。
- 規則：店長無細紋斑點、只有店長在櫃檯後、店裡只有她一個員工、一位長輩＋年輕家人、只有長輩戴助聽器（膚色耳內式）、
  不碰耳朵、手機背面素面、表單空白、沒有字和品牌、白袍沒有繡字。
- 輪播 2048×1152（官網存 2000 寬，不用放大）；首頁活動 2048×896（人物在右半邊，左邊留給網站文案）。各 2 個種子。
用法：/home/john/studio/venv/bin/python queue_klein3_web_1124.py [--dry] [--only w01,hp04]"""
import glob
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
SRC = "/home/john/studio/series/drama01/assets/refs/manager/src"
M1, M2, M3 = (f"{SRC}/{n}" for n in ("mgr_ref1_front_2024.jpg", "mgr_ref2_front_2024.jpg", "mgr_ref3_34smile.jpg"))
R = "/home/john/studio/series/drama01/assets/refs"
FITTING, AUDIO, RECEPT, BOOTH = (f"{R}/store_interior/{n}" for n in ("in_fitting.jpg", "in_audiometer.jpg", "in_reception.jpg", "in_booth.jpg"))
ITE, RIC = f"{R}/products/ha_ite.png", f"{R}/products/ha_ric_beige.png"
SEEDS = {"a": 404, "b": 1717}
SLIDE, HERO = (2048, 1152), (2048, 896)


def ident(n):
    """店長臉部參考的說明（n＝用幾張本人照）。"""
    pics = " and ".join(f"Picture {i}" for i in range(1, n + 1)) if n == 2 else "Picture 1, Picture 2 and Picture 3"
    return (f"{pics} are real casual snapshots of the same Taiwanese woman, the shop manager: keep her real face exactly as in these photos, "
            "her slim oval face, high cheekbones, narrow chin and jawline, eye shape and double eyelids, eyebrows, slender nose, lips and the "
            "shape of her smile; ignore her casual clothes, hair styling and the backgrounds of these photos. ")


LOOK = ("In the new photo the manager's short glossy black hair is neatly cut just below the jawline with soft side-swept bangs, light natural "
        "makeup, and she wears a crisp, perfectly plain white lab coat over a plain navy blue top, with nothing printed, sewn or embroidered on it. ")
SKIN = ("Her skin has a soft matte finish like a light powder foundation: no shine, no glare, no oily or wet look, no specular highlights on her "
        "forehead, nose, cheekbones or chin; even, smooth skin with a subtle real skin texture; no wrinkles, no fine lines around her eyes or "
        "mouth, no lines under her eyes, no spots, no eye bags. Not glossy, not plastic, not airbrushed. ")
LIGHT = ("Soft, diffused, low-contrast light falls evenly on every face with no hot spots; natural true-to-life colors like a real editorial "
         "photograph, not a beauty filter. ")
ELDER = "The elderly person looks healthy, neat and well-groomed, with a warm, natural face. "
CLEAN = ("Every hand has five fingers and natural proportions. No readable text, no letters, no logos, no brand marks anywhere, no watermark. ")
PHONE = "The phone is a plain black smartphone whose back is completely plain matte black with no logo. "
ONLY_MGR = "She is the only person behind the counter and the only staff member in the shop. "


def store(pic, what):
    return f"Picture {pic} is a real photo of the shop's {what}; use it only as a reference for the setting and render the background softly blurred. "


def ite(pic, who, side="the ear facing the camera"):
    return (f"Picture {pic} shows the shape of a small in-the-ear hearing aid shell. In {side}, the {who} wears one such hearing aid, recolored "
            "to a soft skin-tone beige so it blends with the skin; it sits snugly in the bowl of the outer ear at the opening of the ear canal, "
            f"small and discreet. Only the {who} wears a hearing aid; nobody else does. ")


RIGHT_SLIDE = "The people are in the right half of the frame; the left part of the frame is the softly blurred room with open space. "
RIGHT_HERO = ("This is a wide banner: all the people are in the right half of the frame, and the left half is a softly blurred continuation of "
              "the room with open, uncluttered space and no people. ")


def mgr(scene, refs, size, n_mgr=3):
    """有店長的鏡頭：前 n_mgr 張是本人照，後面是場景／商品。"""
    photos = [M1, M2, M3] if n_mgr == 3 else [M1, M3]
    return photos + refs, ident(n_mgr) + LOOK + scene + SKIN + LIGHT + CLEAN, size


def home(scene, refs, size):
    return refs, scene + ELDER + LIGHT + CLEAN, size


def shots():
    s = {}
    # ── 店長一人 ───────────────────────────────────────────
    s["w01"] = mgr(store(4, "small consultation room with white walls, an L-shaped white desk with a red lower panel and red-and-white egg chairs")
                   + "A waist-up portrait of the manager standing alone in this consultation room, facing the camera with her arms loosely folded "
                   "and a warm, confident, approachable smile. She stands in the right third of the frame; the left half is the softly blurred "
                   "consultation room with open space. She is the only person in the picture. ", [FITTING], SLIDE)
    s["w03"] = mgr(store(3, "small consultation room with white walls, red accents and red-and-white egg chairs")
                   + "Picture 4 shows a small beige behind-the-ear hearing aid. A waist-up shot of the manager in the consultation room holding "
                   "up one such small beige hearing aid between her thumb and index finger at shoulder height to show it to the camera, her other "
                   "hand open and palm up just below it, smiling. She stands in the right third of the frame; the left half is the softly blurred "
                   "room with open space. She is the only person in the picture. ", [FITTING, RIC], SLIDE, n_mgr=2)
    s["w05"] = mgr(store(4, "hearing test desk beside a sound booth window")
                   + "A waist-up shot of the manager standing beside the sound booth window, smiling at the camera and holding a simple pair of "
                   "plain gray over-ear hearing test headphones in front of her chest with both hands: one thin black headband and two round gray "
                   "ear cushions with smooth blank surfaces. She stands in the right third of the frame; the left half is the softly blurred test "
                   "room with open space. She is the only person in the picture. ", [AUDIO], SLIDE)
    s["x12"] = mgr(store(4, "reception area with a red feature wall behind a white angled counter")
                   + "The manager stands behind the white reception counter with a warm smile, holding a slim plain cordless phone to her ear with "
                   "one hand while her other hand rests on a closed appointment book with a plain cover. The red wall behind her is a smooth, deeply "
                   "blurred plain red surface with no sign or text. She stands in the right third of the frame; the left half is the softly blurred "
                   "reception area with open space. She is the only person in the picture. ", [RECEPT], SLIDE)
    s["x05"] = mgr(store(3, "reception area with a red feature wall behind a white angled counter")
                   + "Picture 4 shows a small beige behind-the-ear hearing aid. The manager stands behind the white counter and gently wipes one "
                   "such small beige hearing aid with a soft white cloth, holding it between her fingertips, with a small soft brush and an open "
                   "plain white drying box on the counter; she looks up at the camera with a warm smile. The red wall behind her is smooth, deeply "
                   "blurred and plain. She stands in the right third of the frame; the left half is the softly blurred reception area. She is the "
                   "only person in the picture. ", [RECEPT, RIC], SLIDE, n_mgr=2)
    # ── 店長＋客人（一位長輩＋年輕家人）────────────────────────
    s["x16"] = mgr(store(4, "reception area with a red feature wall behind a white angled counter")
                   + "The manager stands behind the white counter, leaning forward slightly and pointing gently at a form lying on the counter. An "
                   "elderly Taiwanese woman in her 70s with short gray hair and her son in his early 40s stand together in front of the counter, "
                   "seen from the side, smiling; the son holds the form so his mother can see it. The form shows only faint blank lines and empty "
                   "boxes. The picture contains exactly one elderly person. " + ONLY_MGR + RIGHT_SLIDE, [RECEPT], SLIDE)
    s["i03"] = mgr(store(4, "reception area with a red feature wall behind a white angled counter")
                   + "The manager stands behind the white counter and leans forward with a warm smile, handing a plain white paper cup of warm water "
                   "across the counter to an elderly Taiwanese man in his 70s, who stands with his daughter in her early 40s in front of the "
                   "counter, both seen from the side and smiling. The picture contains exactly one elderly person. " + ONLY_MGR + RIGHT_SLIDE,
                   [RECEPT], SLIDE)
    s["x04"] = mgr(store(4, "hearing test room with a white desk and a sound booth with a glass wall")
                   + "A hearing test seen across two spaces divided by one clean diagonal line: the thick white edge of the sound booth's glass wall "
                   "runs from the top of the frame, about one third from the left, down to the bottom of the frame, about halfway across. On the left "
                   "side of the line, inside the quiet, softly lit booth, an elderly Taiwanese man in his 70s with gray hair and a light blue shirt "
                   "sits in three-quarter view wearing plain gray test headphones and raising one hand with a small, pleased smile. On the right "
                   "side, in the bright test room, the manager sits at the white desk with one hand on a plain test console, and his daughter in her "
                   "early 40s with shoulder-length dark hair and a beige sweater stands close beside her; both look toward him through the glass "
                   "with warm, encouraging smiles. The picture contains exactly one elderly person. ", [AUDIO], SLIDE)
    s["x07"] = mgr(store(3, "small consultation room with white walls, red accents and red-and-white egg chairs")
                   + ite(4, "elderly man") + "An elderly Taiwanese man in his 70s with short gray hair and a gray checked shirt sits in a "
                   "red-and-white egg chair near the center-right of the frame, smiling, his head turned so that the ear with the hearing aid faces "
                   "the camera. The manager stands beside him holding a small round hand mirror at his eye level so he can see his ear, smiling "
                   "warmly; her hands hold only the mirror and do not touch him. His daughter in her early 40s with shoulder-length dark hair and a "
                   "soft gray sweater stands behind the chair with both hands resting on the chair back, smiling. All three faces are fully inside "
                   "the frame. The picture contains exactly one elderly person. ", [FITTING, ITE], SLIDE, n_mgr=2)
    s["i02"] = mgr(ite(4, "elderly woman") + "A home visit in a tidy, cozy Taiwanese apartment living room in warm afternoon window light. An "
                   "elderly Taiwanese woman in her 70s with short gray hair and a soft lilac cardigan sits on a fabric sofa, smiling. Her "
                   "granddaughter of about 10 sits close beside her on one side, smiling. The manager sits on her other side and holds a small open "
                   "plain white charging case in both hands at chest height, showing it to her with a warm smile; everyone's hands stay on the case "
                   "or in their own laps. All three faces are fully inside the frame. The picture contains exactly one elderly person. ",
                   [ITE], SLIDE)
    # ── 家裡（沒有店長）─────────────────────────────────────
    s["x08"] = home(ite(1, "grandmother") + "A warm photograph: an elderly Taiwanese woman in her 70s with short gray hair and a soft lilac "
                    "cardigan sits by a bright window at home holding a small round hand mirror, smiling at her reflection, seen in three-quarter "
                    "view; her granddaughter of about 20 with long black hair leans in beside her, smiling at the mirror too. The picture contains "
                    "exactly one elderly person. " + RIGHT_SLIDE, [ITE], SLIDE)
    s["x13"] = home(ite(1, "elderly man") + "A warm photograph: an elderly Taiwanese man in his 70s with short gray hair and a light jacket and "
                    "his daughter in her early 40s sit on a wooden park bench under autumn trees, chatting and laughing together in warm afternoon "
                    "sunlight, the background softly blurred. The picture contains exactly one elderly person. ", [ITE], SLIDE)
    s["x14"] = home(ite(1, "grandmother") + "A warm photograph: an elderly Taiwanese woman in her 70s with short gray hair and her "
                    "granddaughter of about 12 sit side by side at a table at home, smiling and waving together during a video call on a tablet "
                    "propped on the table; the tablet's screen faces away from the camera and its back is completely plain. Potted plants and soft "
                    "window light. The picture contains exactly one elderly person. ", [ITE], SLIDE)
    s["x17"] = home(ite(1, "father") + "A warm photograph at a home dining table: a Taiwanese woman in her 40s helps her father in his 70s with "
                    "short gray hair and a cardigan go through a few documents that show only faint blank lines and empty boxes, pointing with a "
                    "pen; both smile. The picture contains exactly one elderly person. ", [ITE], SLIDE)
    s["i04"] = home(ite(1, "grandfather") + "A warm family photograph in a bright Taiwanese apartment living room: a grandfather in his 70s with "
                    "gray hair and a cardigan laughs heartily while chatting with his son, his daughter-in-law and their two young children around "
                    "a low wooden table with a pot of tea, small teacups and a plate of sliced oranges. Everyone faces each other, engaged and "
                    "happy. The picture contains exactly one elderly person. ", [ITE], SLIDE)
    s["x03"] = home("Picture 1 is a real photo of the shop's small sound-proof hearing test booth with a gray chair; use it as a reference for "
                    "the booth. Inside the booth, an elderly Taiwanese man in his 70s with neat gray hair and a light cardigan sits on the gray "
                    "chair wearing plain gray test headphones, raising his right hand with a calm, gentle smile; just outside the open booth door, "
                    "his daughter in her early 40s stands watching him with an encouraging smile. Nobody wears a hearing aid. The picture contains "
                    "exactly one elderly person. ", [BOOTH], SLIDE)
    s["x10"] = home("Picture 1 shows a small beige behind-the-ear hearing aid. At a dining table at home, an elderly Taiwanese man in his 70s "
                    "with gray hair, reading glasses and a cardigan carefully wipes one such small beige hearing aid with a soft cloth, a small "
                    "round drying box open beside him; his grandson of about 16 sits next to him, watching and smiling. Nobody is wearing a hearing "
                    "aid at this moment. The picture contains exactly one elderly person. ", [RIC], SLIDE)
    # ── 首頁活動（寬版，人物在右半邊）──────────────────────────
    s["hp01"] = home(ite(1, "grandmother") + "Morning at home on a light fabric sofa by a bright window, a cup of tea on the side table. An "
                     "elderly Taiwanese woman in her early 70s with short neat gray hair and a soft lilac cardigan holds a smartphone in both "
                     "hands at chest height, listening closely with a delighted, focused smile, its screen facing her; her granddaughter of about "
                     "20 with long black hair and a cream sweater sits close beside her, leaning in to look at the phone and cheering her on. "
                     + PHONE + "The picture contains exactly one elderly person. " + RIGHT_HERO, [ITE], HERO)
    s["hp02"] = home(ite(1, "grandfather") + "A bright Taiwanese apartment living room with a fabric sofa and soft window light. An elderly "
                     "Taiwanese man in his 70s with neat gray hair and a light gray cardigan sits on the sofa holding a smartphone, its screen "
                     "facing him; his granddaughter of about 10 with black hair in a ponytail and a yellow sweater sits close beside him, leaning "
                     "on his shoulder and looking at the phone with him, both laughing happily. " + PHONE
                     + "The picture contains exactly one elderly person. " + RIGHT_HERO, [ITE], HERO)
    s["hp03"] = home(ite(1, "father") + "Early morning at a small wooden dining table by a sunny window in a Taiwanese apartment, with a cup of "
                     "tea and a small plate of steamed buns. An elderly Taiwanese man in his late 60s with short gray hair and a navy polo shirt "
                     "holds a smartphone in one hand at chest height, its screen facing him, listening with a calm, pleased smile; his son in his "
                     "early 40s in a light blue shirt sits across the corner of the table with a cup of coffee, smiling at him. " + PHONE
                     + "The picture contains exactly one elderly person. " + RIGHT_HERO, [ITE], HERO)
    s["hp04"] = mgr(store(4, "reception area with a red feature wall behind a white angled counter")
                    + "The manager stands behind the white counter and leans forward with a patient smile, pointing gently toward a smartphone "
                    "held by an elderly Taiwanese woman in her 70s with short gray hair and a soft beige blouse, who stands in front of the counter, "
                    "seen from the side, smiling as she learns; the phone's screen faces the two women. " + PHONE + "Her granddaughter of about "
                    "20 with long black hair stands beside her with one hand on her grandmother's back, smiling. The red wall is a smooth, deeply "
                    "blurred plain red surface. The picture contains exactly one elderly person. " + ONLY_MGR + RIGHT_HERO, [RECEPT], HERO)
    s["hp05"] = mgr(store(4, "reception area with a red feature wall behind a white angled counter")
                    + "The manager stands behind the white counter and, with a bright gentle smile, hands a small plain kraft-paper gift bag with "
                    "rope handles across the counter to a delighted elderly Taiwanese man in his 70s with neat gray hair and a light blue shirt, who "
                    "stands in front of the counter, seen from the side, reaching out with both hands to receive it. His granddaughter of about 20 "
                    "stands beside him, smiling and clapping softly. The bag is completely plain. The red wall is a smooth, deeply blurred plain "
                    "red surface. The picture contains exactly one elderly person. " + ONLY_MGR + RIGHT_HERO, [RECEPT], HERO)
    return s


def main():
    dry = "--dry" in sys.argv
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    n = 0
    for i, (k, (imgs, prompt, (w, h))) in enumerate(shots().items()):
        if only and k not in only:
            continue
        assert len(imgs) <= 4, k
        for p in imgs:
            assert os.path.exists(p), p
        for ab, seed in SEEDS.items():
            jid = f"k3w_{k}_{ab}"
            f = f"{Q}/9930{i:02d}{ab}k_{jid}.json"
            if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
                continue
            j = {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 71 if k.startswith("hp") else 70,
                 "image_paths": imgs, "prompt": prompt, "width": w, "height": h,
                 "note": "11-24 john：改用 FLUX.3、撤 AI 文字、H3 封存 → 官網上線中的 H3 圖全部用 FLUX.3 重拍（只用真實參考照）"}
            n += 1
            if dry:
                print(jid, w, h, len(imgs), len(prompt))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
