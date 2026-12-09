"""11-19 22:1x john：「每日聽力練習連續 7 天 +10 點」→「斷掉就從頭算…做幾張宣傳給 Facebook、LINE 和首頁輪播廣告。排入工作室行程」
每日聽練集點活動的宣傳照。全部拍寬幅 1280×720、人物在右半邊：
  首頁輪播直接用（左邊放首頁固定標題）；Facebook（1080×1350）、LINE（1040×1040）用 compose_promo.py 裁上半＋下面排字。
AI 不寫字：畫面裡不能有可讀的字、商標；手機一律螢幕朝向使用者、鏡頭看不到螢幕，背面素面（11-19 平板背面假字的教訓）。
門市規則照 drama01：店裡只有店長一個員工、只有一座櫃檯、櫃檯裡只有店長。客人、家人都是虛構的一般人（不放好評分享）。
有店長的鏡頭沿用 queue_web_skin_1119 的新做法（店長原照當臉部參考＋真實膚質＋修膚 0.35；今晚同一夜班在試）：
  edit 種子 303／404 ＋ edit_full；沒店長的 e／f（Qwen 55／66）＋k（FLUX.3 klein）。
審圖照規則：手放大數（每隻手接到一條手臂）、手機背面、耳朵上的助聽器只有一顆。用法：python3 queue_promo_1119.py [--dry]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/john/studio/series/drama01/tools")
import queue_mt01 as m1  # noqa: E402
import queue_web_1118 as w  # noqa: E402
from queue_web_skin_1119 import FACE, REAL, SKIN  # noqa: E402
from requeue_1118c import VARS, put  # noqa: E402

HA = w.HA
IN_REC = w.IN_REC
NOTE = "11-19 john：每日聽練連續 7 天 +10 點活動宣傳（FB／LINE／首頁輪播）"
PHONE = (" She holds a plain black smartphone in both hands at chest height; the screen faces her and cannot be seen by the camera; "
         "the back of the phone is plain black with no logo, no text and no camera bump details.")
LIFE = (" Warm lifestyle photography, soft natural window light, 50mm lens, natural true-to-life colors, crisp focus on the faces. "
        + SKIN + " No posters, no calendars, no brand names, no logos, no watermark. No readable text anywhere.")
WIDE = (" Composition for a wide website banner: the people are in the right half of the frame; the left half is a calm, softly "
        "blurred part of the room with open space.")
HA_1 = "Picture 1 is a small beige hearing aid. "
MGR = FACE + " "
STORE_PHOTO = (" Professional commercial healthcare photography: bright, clean and warm, soft diffused light, 85mm lens, shallow "
               "depth of field, natural true-to-life colors, crisp focus on the faces." + SKIN + " She is the only staff member in "
               "the shop and the only person behind the counter. No posters, no brand names, no logos, no prices, no watermark. "
               "No readable text anywhere.")
COAT = " Her crisp white lab coat is completely plain, with nothing printed, sewn or embroidered on it, worn over a navy blue top."

# (鏡頭, 有店長, 參考圖, 提示詞)
SHOTS = [
    # 在家每天練：主視覺
    ("p01", False, [HA], HA_1 + "Morning at home: an elderly Taiwanese woman in her early 70s (short neat gray hair, soft lilac "
     "cardigan, kind face) sits on a light fabric sofa by a bright window in a tidy Taiwanese apartment living room, listening "
     "closely to her phone with a delighted, focused smile, as if she just got an answer right in a little listening game. A tiny "
     "beige hearing aid like Picture 1 sits discreetly behind her right ear, only one on that ear." + PHONE
     + " A cup of tea on the side table." + WIDE + LIFE),
    # 家人一起鼓勵
    ("p02", False, [HA], HA_1 + "A warm moment at home in a bright Taiwanese apartment living room: an elderly Taiwanese man in "
     "his 70s (neat gray hair, light gray cardigan) sits on a sofa holding a plain black smartphone, its screen facing him and "
     "not visible to the camera, its back plain black with no logo; his granddaughter of about 10 (black hair in a ponytail, "
     "yellow sweater) sits close beside him, leaning on his shoulder and looking at his phone screen with him, both laughing "
     "happily. A tiny beige hearing aid like Picture 1 sits discreetly behind his ear. Each person has exactly two hands and two "
     "arms." + WIDE + LIFE),
    # 每天的小習慣（早餐桌）
    ("p03", False, [HA], HA_1 + "Early morning at a small wooden dining table by a sunny window in a Taiwanese apartment: an "
     "elderly Taiwanese man in his late 60s (short gray hair, navy polo shirt) sits with a cup of tea and a small plate of "
     "steamed buns, holding a plain black smartphone in one hand at chest height, its screen facing him and not visible to the "
     "camera, its back plain black with no logo, listening with a calm, pleased smile, as part of his daily routine. A tiny "
     "beige hearing aid like Picture 1 sits discreetly behind his ear." + WIDE + LIFE),
    # 門市幫忙設定（店長）
    ("p04", True, [REAL, IN_REC], MGR + w.REC + "She stands behind the white reception counter and leans forward with a warm, "
     "patient smile, pointing gently toward the phone held by an elderly Taiwanese woman in her 70s (short gray hair, soft "
     "beige blouse) who stands in front of the counter, seen from the side, smiling as she learns; the woman holds a plain "
     "black smartphone with its screen facing the two of them and not visible to the camera, its back plain black with no "
     "logo." + COAT + WIDE.replace("the people are", "the two women are") + STORE_PHOTO),
    # 集點換小禮物（店長）
    ("p05", True, [REAL, IN_REC], MGR + w.REC + "She stands behind the white reception counter and, with a bright smile, hands "
     "a small plain kraft-paper gift bag with rope handles (no printing, no logo) across the counter to a delighted elderly "
     "Taiwanese man in his 70s (neat gray hair, light blue shirt) who stands in front of the counter, seen from the side, "
     "reaching out with both hands to receive it. Each person has exactly two hands and two arms." + COAT
     + WIDE.replace("the people are", "the two people are") + STORE_PHOTO),
]


def main():
    dry = "--dry" in sys.argv
    n = 0
    for k, (sid, mgr, refs, prompt) in enumerate(SHOTS):
        missing = [p for p in refs if not os.path.exists(p)]
        assert not missing, f"{sid} 參考圖不見了：{missing}"
        vers = ([("edit", 303, "s1"), ("edit", 404, "s2"), ("edit_full", 303, "full")] if mgr
                else [(VARS[v][1], VARS[v][0], v) for v in "efk"])
        for kind, seed, tag in vers:
            j = {"id": f"promo_{sid}_{tag}", "kind": kind, "card": "5717", "seed": seed, "image_paths": refs,
                 "prompt": prompt, "width": 1280, "height": 720, "retouch": 0.35, "note": NOTE}
            put(j, f"97{k:02d}{tag[-1]}_{j['id']}.json", dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
