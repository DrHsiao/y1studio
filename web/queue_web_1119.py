"""11-19 07:2x john：「每個子主題的上方也用輪播，多做一些讓每次都不同」→ 子頁面橫幅的照片池（依主題）。
沿用 queue_web_1118 的店長（drama01 定稿 v3b）、店內實景照、醫療業商業攝影風格；白袍素面（john 11-19 繡字全拿掉）。
門市規則照 drama01：店裡只有店長一個員工、只有一座櫃檯、櫃檯裡只有店長、修理保養只拍背影不照機器。
構圖一律人物在右三分之一（子頁面輪播的字放左邊）。客人、家人都是虛構的一般人，不放好評分享。
每鏡 e／f（Qwen 種子 55／66）＋k（FLUX.3 klein）。用法：python3 queue_web_1119.py [--dry]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/john/studio/series/drama01/tools")
import queue_mt01 as m1  # noqa: E402
import queue_web_1118 as w  # noqa: E402
from requeue_1118c import VARS, put  # noqa: E402

R = m1.R
I = f"{R}/store_interior"
IN_BOOTH = f"{I}/in_booth.jpg"
CHARGER = f"{R}/products/charger_case.png"
HA, P1, FIT, REC, HERO = w.HA, w.P1, w.FIT, w.REC, w.HERO
ONLY = " She is the only staff member in the shop."
LIFE = (" Warm lifestyle photography for a clinic website, soft natural window light, 50mm lens, natural true-to-life colors, "
        "crisp focus on the faces." + m1.SKIN + " No posters, no brand names, no logos, no watermark. No readable text anywhere.")
HERO_P = (" Composition for a wide website banner: the people are in the right half of the frame; the left third is a calm, "
          "softly blurred part of the scene with open space.")
HA_TINY = "Picture 1 is a small beige hearing aid. "

# (鏡頭, 主題, 參考圖, 提示詞, 有店長＝加白袍與醫療商業攝影風格)
SHOTS = [
    # 服務據點／關於我們
    ("x01", "store", [w.MGR_F, m1.ST_DAY], P1 + m1.ROW.replace("Picture 1", "Picture 2") + " She stands just outside the open glass "
     "door of the red hearing aid shop on the wide brick sidewalk in soft morning light, smiling warmly at the camera, one hand "
     "gesturing toward the door; knee-up shot." + HERO + m1.SIGN3, True),
    ("x02", "store", [w.IN_REC], "Picture 1 is the inside of a small hearing aid shop. The same shop, empty and ready to welcome "
     "visitors in the morning: bright warm light, tidy white counter in front of the red feature wall, black leather sofa, small "
     "white round tables with red-and-white egg chairs, a black TV high on the wall. Wide shot from the glass door. Keep the shop "
     "layout and the logo on the red wall exactly as in the reference; no posters, no papers, no people." + LIFE, False),
    # 服務項目／聽力測驗
    ("x03", "hearing", [IN_BOOTH], "Picture 1 is the small sound-proof hearing test booth of a hearing aid shop. Inside this booth an "
     "elderly Taiwanese man in his 70s (neat gray hair, light cardigan) sits on the gray chair wearing blue-and-gray hearing test "
     "headphones, raising his right hand with a calm, gentle smile, as in a hearing test. Seen through the open booth door." + HERO_P + LIFE, False),
    ("x04", "hearing", [w.MGR_34L, w.IN_AUD], P1 + "Picture 2 is the hearing test desk next to the sound booth window in her shop. "
     "She sits at this desk operating the hearing test machine, looking up at the camera with a reassuring smile; through the "
     "small booth window behind her, an elderly man wearing headphones is softly visible." + HERO, True),
    ("x05", "services", [w.MGR_34R, w.IN_REC], P1 + w.REC + "Seen from behind over her shoulder at the white reception counter: her "
     "hands gently clean a small beige hearing aid with a soft brush on a white cloth. Her face is not visible. No machines, no "
     "tools other than the small brush." + HERO + ONLY, True),
    ("x06", "services", [w.MGR_F, w.IN_FIT], P1 + w.FIT + "In this consultation room she sits at the white desk, smiling and listening "
     "to an elderly Taiwanese woman in her 70s (short gray hair, soft blue blouse) and her son in his 40s (neat short hair, gray "
     "sweater), who sit in the red-and-white egg chairs; the mother is talking and laughing. Seen from the side so all three faces "
     "are visible." + ONLY, True),
    # 助聽器介紹
    ("x07", "products", [w.MGR_34R, HA, w.IN_FIT], P1 + "Picture 2 is a small beige hearing aid. Picture 3 is the consultation room "
     "of her hearing aid shop. In this room an elderly Taiwanese man in his 70s sits in a red-and-white egg chair; she stands beside "
     "him and gently places the small hearing aid from Picture 2 behind his ear, both smiling." + HERO + ONLY, True),
    ("x08", "products", [HA], HA_TINY + "An elderly Taiwanese woman in her 70s (short gray hair, soft lilac cardigan) sits by a "
     "bright window at home holding a small hand mirror, smiling at her reflection as she touches her ear; a tiny beige hearing aid "
     "like Picture 1 sits discreetly behind her ear." + HERO_P + LIFE, False),
    # 使用小教室
    ("x09", "care", [CHARGER], "Picture 1 is a small white charging case for hearing aids. Close-up on a wooden table at home in "
     "morning light: the gentle hands of an elderly person place two small beige hearing aids into the open charging case from "
     "Picture 1; a cup of tea and reading glasses nearby, softly blurred." + HERO_P + LIFE, False),
    ("x10", "care", [HA], HA_TINY + "At a dining table at home, an elderly Taiwanese man in his 70s (gray hair, reading glasses, "
     "cardigan) carefully wipes a small beige hearing aid like Picture 1 with a soft cloth, a small round drying box open beside "
     "him, a calm smile." + HERO_P + LIFE, False),
    # 線上預約
    ("x11", "booking", [HA], HA_TINY + "On a sofa at home, a Taiwanese woman in her 40s helps her mother in her 70s book an "
     "appointment on a smartphone; they lean together looking at the phone and smile (the screen is not visible). A tiny beige "
     "hearing aid like Picture 1 behind the mother's ear." + HERO_P + LIFE, False),
    ("x12", "booking", [w.MGR_F, w.IN_REC], P1 + w.REC + "She stands behind the white reception counter talking on a cordless phone "
     "with a warm smile, writing an appointment on a small notepad (no readable text)." + HERO + ONLY, True),
    # 聽力專欄
    ("x13", "column", [HA], HA_TINY + "An elderly Taiwanese couple in their 70s sit on a wooden park bench under autumn trees, "
     "chatting and laughing together in warm afternoon sunlight; a tiny beige hearing aid like Picture 1 behind the man's ear." + HERO_P + LIFE, False),
    ("x14", "column", [HA], HA_TINY + "At home, an elderly Taiwanese woman in her 70s smiles and waves during a video call on a "
     "tablet propped on the table (the screen faces away from the camera); a tiny beige hearing aid like Picture 1 behind her ear; "
     "potted plants and soft window light." + HERO_P + LIFE, False),
    ("x15", "column", [HA], HA_TINY + "A grandfather in his 70s walks hand in hand with his granddaughter of about 6 along a tree-lined "
     "riverside path in Taipei in soft morning light, both laughing as she tells him something; a tiny beige hearing aid like "
     "Picture 1 behind his ear. Seen from the front at a slight angle." + HERO_P + LIFE, False),
    # 補助小幫手
    ("x16", "subsidy", [w.MGR_F, w.IN_REC], P1 + w.REC + "She stands behind the white reception counter and kindly explains a printed "
     "form (lines and boxes only, no readable text) to an elderly Taiwanese couple in their 70s standing at the counter, seen from "
     "the side, all smiling." + ONLY, True),
    ("x17", "subsidy", [HA], HA_TINY + "At a home dining table, a Taiwanese woman in her 40s helps her father in his 70s go through a "
     "few documents (blank lines and boxes only, no readable text), pointing with a pen; both smile. A tiny beige hearing aid like "
     "Picture 1 behind the father's ear." + HERO_P + LIFE, False),
    # 關於我們／常見問題
    ("x18", "about", [w.MGR_34R, w.IN_ENT], P1 + "Picture 2 is the inside of her hearing aid shop seen toward the glass front door. "
     "She sits on the black leather sofa near the door with a tablet on her lap, turned toward the camera with a friendly smile, "
     "ready to answer questions; soft daylight from the street." + HERO + ONLY, True),
]


def main():
    dry = "--dry" in sys.argv
    n = 0
    for k, (sid, topic, refs, prompt, mgr) in enumerate(SHOTS):
        assert all(os.path.exists(p) for p in refs), refs
        body = prompt + (w.COAT + w.PHOTO.replace(" on her face", " on the faces") if mgr else "")
        for v in "efk":
            seed, kind = VARS[v]
            j = {"id": f"web2_{sid}_{v}", "kind": kind, "card": "any", "seed": seed, "image_paths": refs, "prompt": body,
                 "width": 1280, "height": 720, "retouch": m1.RETOUCH, "note": f"11-19 官網子頁輪播（{topic}）"}
            put(j, f"92{k:02d}{v}_{j['id']}.json", dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
