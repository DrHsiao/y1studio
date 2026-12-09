"""11-18 21:2x john：「就用修飾過的店長，模仿其他醫療事業模特兒的動作。白袍上绣「韻譯助聽器」、「洪婕羚」不用太大看的出來即可」
官網首頁輪播＋各頁「人」的畫面。店長＝drama01 定稿 v3b（修膚過、35 歲），場景＝john 的店內實景照。
白袍一律畫素面，繡字之後用 embroider.py 貼上（AI 寫中文會錯字，「婕」「羚」尤其）。
w＝店長形象（醫療業模特兒姿勢）；i＝跟客人、家人的互動情境。每鏡 e／f（Qwen 種子 55／66）＋k（FLUX.3 klein）三版。
用法：python3 queue_web_1118.py [--dry]"""
import os
import sys

sys.path.insert(0, "/home/john/studio/series/drama01/tools")
import queue_mt01 as m1  # noqa: E402
from requeue_1118c import VARS, put  # noqa: E402

R = m1.R
MGR_F, MGR_34R, MGR_34L = m1.MGR_FRONT, m1.MGR_34R, m1.MGR_PROFILE
I = f"{R}/store_interior"
IN_FIT, IN_AUD, IN_REC, IN_ENT = f"{I}/in_fitting.jpg", f"{I}/in_audiometer.jpg", f"{I}/in_reception.jpg", f"{I}/in_entrance.jpg"
HA = m1.HA_RIC

COAT = (" Her crisp, well-fitted white lab coat is completely plain, with nothing printed, sewn or embroidered on it, "
        "worn over a navy blue top.")
PHOTO = (" Professional commercial healthcare photography for a clinic website: bright, clean and warm, soft diffused light, "
         "85mm lens, shallow depth of field so the background is softly blurred, natural true-to-life colors, crisp focus "
         "on her face." + m1.SKIN + " Elegant, confident and approachable, like a model in a premium medical clinic "
         "advertisement. No posters, no brand names, no logos, no prices, no watermark. No readable text anywhere.")
HERO = " Composition for a wide website banner: she is in the right third of the frame; the left half is calm, softly blurred background with open space."
P1 = f"Picture 1 shows {m1.MGR}. "
FIT = ("Picture 2 is the small bright consultation room of her hearing aid shop: white walls, an L-shaped white desk with a red "
       "lower panel, a small window into the sound booth, red-and-white egg chairs, gray striped carpet. ")
REC = ("Picture 2 is the reception area of her hearing aid shop: a red feature wall behind a white angled counter, white side "
       "walls, gray striped carpet; the logo on the red wall is far out of focus and unreadable. ")

SHOTS = [
    # ── 店長形象（醫療業模特兒常見姿勢）──
    ("w01", [MGR_F, IN_FIT], P1 + FIT + "She stands in front of this consultation room facing the camera, arms folded loosely "
     "across her chest, a warm confident smile, head tilted very slightly; waist-up shot." + HERO),
    ("w02", [MGR_34R, IN_REC], P1 + REC + "She stands in front of this reception area, turned three-quarters toward the camera, "
     "holding a white tablet computer against her chest with both hands, smiling at the camera; waist-up shot." + HERO),
    ("w03", [MGR_F, HA, IN_FIT], P1 + "Picture 2 is a small beige hearing aid. Picture 3 is the consultation room of her "
     "hearing aid shop. Medium close-up: she holds the small hearing aid from Picture 2 delicately between her thumb and index "
     "finger at chest height, presenting it toward the camera, her other hand open beneath it, smiling at the camera; the "
     "consultation room from Picture 3 softly blurred behind her." + HERO),
    ("w04", [MGR_F, IN_FIT], P1 + FIT + "She sits at the white L-shaped desk of this consultation room, hands lightly folded on "
     "the desk, leaning slightly forward with a welcoming smile at the camera, as if greeting a client who has just sat down; "
     "a hearing test machine on the desk beside her." + HERO),
    ("w05", [MGR_34R, IN_AUD], P1 + "Picture 2 is the hearing test desk next to the sound booth window in her shop. She stands "
     "beside the sound booth window, holding a pair of blue-and-gray hearing test headphones in one hand, smiling at the "
     "camera; waist-up shot." + HERO),
    ("w06", [MGR_F, IN_ENT], P1 + "Picture 2 is the inside of her hearing aid shop seen toward the glass front door: a black "
     "leather sofa on the left, small white round tables with red-and-white egg chairs on the right. She stands inside the shop "
     "near the glass door, making a gracious welcoming gesture with her right palm open toward the shop, smiling warmly at "
     "the camera; knee-up shot; soft daylight from the street through the glass door behind her." + HERO),
    ("w07", [MGR_34R, IN_FIT], P1 + FIT + "Head-and-shoulders portrait, three-quarter view, gentle natural smile, looking at the "
     "camera; the consultation room softly blurred into white and red tones behind her."),
    ("w08", [MGR_34L, IN_REC], P1 + REC + "She stands behind the white reception counter, writing on a white clipboard, and "
     "looks up at the camera with a bright smile; waist-up shot; she is the only person behind the counter." + HERO),
    # ── 互動情境（客人、家人；都是一般人，不冒充真實客人）──
    ("i01", [MGR_F, IN_FIT], P1 + FIT + "In this consultation room she sits at the white desk, turned toward an elderly Taiwanese "
     "man in his 70s (neat gray hair, light blue shirt, kind face) and his daughter in her 40s (shoulder-length black hair, beige "
     "sweater), who sit in the red-and-white egg chairs. She explains with a friendly smile, pointing with a pen at a printed "
     "hearing chart on the desk (simple lines only, no text); the father leans in, nodding and smiling, and his daughter rests a "
     "hand on his arm. Seen from the side so all three faces are visible."),
    ("i02", [MGR_34R, HA], P1 + "Picture 2 is a small beige hearing aid. Home visit: in a cozy, tidy Taiwanese apartment living "
     "room in warm afternoon light, she crouches beside an elderly Taiwanese woman in her 70s (short gray hair, soft lilac "
     "cardigan) who sits on a fabric sofa, gently fitting the small hearing aid from Picture 2 behind the woman's ear; the woman "
     "smiles, and her granddaughter of about 10 sits beside her, smiling. A small white carrying case on the coffee table." + HERO),
    ("i03", [MGR_F, IN_REC], P1 + REC + "She stands behind the white reception counter and leans forward with a warm smile to "
     "greet an elderly Taiwanese couple in their 70s who stand at the counter, seen from the side and smiling, as she hands them "
     "a paper cup of warm water. She is the only person behind the counter."),
    ("i04", [HA], "Picture 1 is a small beige hearing aid. A warm family moment in a bright Taiwanese apartment living room: a "
     "grandfather in his 70s (gray hair, cardigan) laughs heartily while chatting with his son, daughter-in-law and two "
     "grandchildren around a low wooden table with a pot of tea, small teacups and a plate of sliced oranges. A tiny beige "
     "hearing aid like Picture 1 sits discreetly behind his ear. Everyone faces each other, engaged and happy. Composition for a wide website banner: the family is in the right two-thirds of the frame; the left third is a calm, softly blurred part of the room with open space."),
]


def main():
    dry = "--dry" in sys.argv
    n = 0
    for k, (sid, refs, prompt) in enumerate(SHOTS):
        assert all(os.path.exists(p) for p in refs), refs
        if sid == "i04":   # 沒有店長：不加白袍、改成生活攝影
            body = prompt + (" Warm lifestyle photography for a clinic website, soft natural window light, 50mm lens, natural colors, crisp focus on the faces."
                             + m1.SKIN + " No posters, no brand names, no logos, no watermark. No readable text anywhere.")
        else:
            body = prompt + COAT + (PHOTO.replace(" on her face", " on the faces") if sid.startswith("i") else PHOTO)
        for v in "efk":
            seed, kind = VARS[v]
            j = {"id": f"web_{sid}_{v}", "kind": kind, "card": "any", "seed": seed, "image_paths": refs, "prompt": body,
                 "width": 1280, "height": 720, "retouch": m1.RETOUCH, "note": "11-18 官網形象：修飾過的店長＋醫療業模特兒姿勢；白袍素面，繡字之後貼"}
            put(j, f"9{k:02d}{v}_{j['id']}.json", dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
