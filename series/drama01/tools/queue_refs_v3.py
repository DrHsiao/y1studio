"""drama01 參考圖第 3 版（2026-11-16 john）：
1.「店長設定35歲，你都畫太老」→ 舊定稿寫成 40 多歲、頭髮往後梳緊，改照本人照片：35 歲、短髮側分瀏海、自然垂下
2.「店隔壁是眼鏡行，還有大樓入口，你再確定一下我的照片」「左邊沒開的店面設定成元大銀行」
   → 街景照 john 的 Google 地圖截圖：左＝元大銀行（鐵捲門拉下）、中＝睿聲、右＝眼鏡行、再右＝大樓挑高大廳、轉角才是老巷子
產出在 /mnt/hdd/studio/output/<日>/r3_*/，john 看過才搬進 refs/*/canon。
"""
import json

Q = "/mnt/hdd/studio/queue"
R = "/home/john/studio/series/drama01/assets/refs"
MGR = [f"{R}/manager/src/mgr_ref1_front_2024.jpg", f"{R}/manager/src/mgr_ref2_front_2024.jpg",
       f"{R}/manager/src/mgr_ref3_34smile.jpg"]
WHO = ("Pictures 1, 2 and 3 show the same real woman. She is 35 years old. Keep her exact identity: the same face shape, "
       "eyes, eyebrows, nose, mouth and skin tone, and her own hairstyle from the photos: short black hair ending just "
       "below the jawline, side-parted, with soft side-swept bangs, loosely tucked behind her ears, not slicked back and "
       "not tied tightly. Keep her looking 35: youthful smooth skin, no added wrinkles, no deepened smile lines, no aging. ")
COAT = ("She wears a clean white doctor's lab coat over a simple dark navy top, with no name tag, no logo and no text. "
        "Realistic photograph, natural skin texture, soft bright natural light, sharp focus.")
jobs = [
    ("r3_mgr_front_a", 11, (864, 1152), MGR, WHO + "Head-and-shoulders portrait, front view, gentle friendly smile, "
     "plain soft off-white background. " + COAT),
    ("r3_mgr_front_b", 23, (864, 1152), MGR, WHO + "Head-and-shoulders portrait, front view, warm natural smile, "
     "plain soft off-white background. " + COAT),
    ("r3_mgr_34l", 11, (864, 1152), MGR, WHO + "Head-and-shoulders portrait in three-quarter view, her face turned "
     "toward her left, calm kind expression, plain soft off-white background. " + COAT),
    ("r3_mgr_34r", 11, (864, 1152), MGR, WHO + "Head-and-shoulders portrait in three-quarter view, her face turned "
     "toward her right, calm kind expression, plain soft off-white background. " + COAT),
    ("r3_mgr_profile", 11, (864, 1152), MGR, WHO + "Head-and-shoulders portrait in side profile view, looking to the "
     "left, relaxed expression, plain soft off-white background. " + COAT),
    ("r3_mgr_counter", 11, (1280, 720), MGR[:2] + [f"{R}/store/canon/st2_reception.png"],
     "Pictures 1 and 2 show the same real woman. She is 35 years old. Keep her exact identity: the same face shape, eyes, "
     "eyebrows, nose, mouth and skin tone, and her own short black side-parted hair with side-swept bangs, loosely tucked "
     "behind her ears. Keep her looking 35, youthful, no aging. Picture 3 is the reception area of her hearing aid store. "
     "Medium shot: she stands behind the white reception counter of Picture 3, smiling and gesturing politely toward the "
     "waiting bench. Keep the store interior of Picture 3. " + COAT),
]
NO = ("Remove all cars, scooters, bicycles, trucks, people, license plates, house numbers, posters, promotional banners, "
      "prices, brand names, map icons and any other text except the signs described. ")
ROW = ("The ground floor of a tall modern granite-clad residential tower on a wide tree-lined main road in Taipei, "
       "with a brick-patterned sidewalk and a red curb. Keep the building facade, granite pillars, wall lamps and the "
       "order of the storefronts exactly as in Picture 1: on the left, closed bank storefronts with their gray metal "
       "rolling shutters pulled all the way down and a sign above reading 「元大銀行」; in the middle, the hearing aid "
       "store with its red sign, the S-shaped logo and the Chinese name 「睿聲助聽器」 kept exactly as it is, and a glass "
       "door; immediately to its right, an optical shop with a plain blue sign with the white Chinese characters 「眼鏡」 "
       "and a clean glass shop window; further right, the building's main lobby entrance: a tall recessed two-storey "
       "entrance between thick granite columns with glass doors. The LED banner under the red sign is switched off and blank. ")
FRONT = ("Picture 1 shows the hearing aid store and its neighbor. Keep the granite facade, pillars and wall lamps. "
         "Keep the red sign with the S-shaped logo and the Chinese name 「睿聲助聽器」 exactly as it is. The optical shop "
         "immediately to the right has a plain blue sign with the white Chinese characters 「眼鏡」 and a clean glass "
         "window. At the far left edge, the neighboring bank's gray rolling shutter is pulled down. The LED banner under "
         "the red sign is switched off and blank. ")
jobs += [
    ("r3_st_row_day", 11, (1280, 720), [f"{R}/store_exterior/out_row.jpg"], "Picture 1 is a real street. " + ROW +
     "Early morning, soft sunlight from the side, the hearing aid store's glass door glowing warm white. " + NO +
     "Realistic street photograph, eye level from across the sidewalk, sharp focus."),
    ("r3_st_row_day_b", 23, (1280, 720), [f"{R}/store_exterior/out_row.jpg"], "Picture 1 is a real street. " + ROW +
     "Early morning, soft sunlight from the side, the hearing aid store's glass door glowing warm white. " + NO +
     "Realistic street photograph, eye level from across the sidewalk, sharp focus."),
    ("r3_st_row_night", 11, (1280, 720), [f"{R}/store_exterior/out_row.jpg"], "Picture 1 is a real street. " + ROW +
     "Night: street lamps, the red sign lit, the hearing aid store's own rolling shutter pulled halfway down with warm "
     "light inside, the optical shop dark, the lobby softly lit. " + NO + "Realistic night street photograph, sharp focus."),
    ("r3_st_corner", 11, (1280, 720), [f"{R}/store_exterior/out_row_corner.jpg"],
     "Picture 1 is a real street corner. Keep the building, the storefront order and the trees exactly as in Picture 1: "
     "the hearing aid store with its red sign 「睿聲助聽器」 and S-shaped logo kept exactly as it is, the optical shop "
     "immediately to its right with a plain blue sign with the white Chinese characters 「眼鏡」, then the tall recessed "
     "lobby entrance between thick granite columns, then the corner where a narrow old lane with older five-storey "
     "apartments turns off the main road. The LED banner under the red sign is switched off and blank. Early morning, "
     "soft sunlight. " + NO + "Realistic street photograph, sharp focus."),
    ("r3_st_lane", 11, (1280, 720), [f"{R}/store_exterior/out_corner_lane.jpg"],
     "Picture 1 is a real street corner in Taipei. Keep everything as in Picture 1: the granite corner of the modern tower "
     "with its tall lobby columns on the left, and the narrow old lane turning off to the right, with the road marking, "
     "the green pedestrian lane, potted plants and the older apartments. Early morning, soft sunlight. " + NO +
     "Realistic street photograph, sharp focus."),
    ("r3_st_front", 11, (1280, 720), [f"{R}/store_exterior/out_street.jpg"], FRONT +
     "Morning, the store's glass door glowing warm white inside. " + NO + "Realistic photograph, eye level, sharp focus."),
    ("r3_st_front_b", 23, (1280, 720), [f"{R}/store_exterior/out_street.jpg"], FRONT +
     "Morning, the store's glass door glowing warm white inside. " + NO + "Realistic photograph, eye level, sharp focus."),
    ("r3_st_front_night", 11, (1280, 720), [f"{R}/store_exterior/out_street.jpg"], FRONT +
     "Night: the red sign lit, the store's rolling shutter pulled halfway down with warm light inside, the optical shop "
     "dark with its shutter down, a street lamp glow. " + NO + "Realistic night photograph, sharp focus."),
]
for i, (jid, seed, (w, h), imgs, prompt) in enumerate(jobs):
    job = {"id": jid, "kind": "edit", "card": "any", "seed": seed, "width": w, "height": h, "image_paths": imgs,
           "prompt": prompt, "_purpose": "drama01 參考圖 v3（11-16 john：店長 35 歲；隔壁眼鏡行、大樓入口、左邊元大銀行）"}
    path = f"{Q}/{400 + i}_{jid}.json"
    json.dump(job, open(path, "w"), ensure_ascii=False, indent=1)
    print(path)
