"""參考圖 v3d（11-16 07:1x john 追加 /home/john/studio/misc/pic202611160710/）：
「門市當時是閎大通訊，左邊有雙併的元大銀行，再過去是宏記鑽石，然後一個大樓入口有延伸露台，再往左有合作金庫銀行。
  門市的右邊有中天眼鏡，然後大樓另一入口有延伸露台。」
整排用舊照（閎大通訊時期）當底，中間招牌換成睿聲（Picture 2＝門市正面照的紅招牌）。"""
import json
Q = "/mnt/hdd/studio/queue"
E = "/home/john/studio/series/drama01/assets/refs/store_exterior"
NO = ("Remove all scooters, bicycles, cars, people, license plates, posters, promotional banners, prices, map icons "
      "and the house numbers. ")
ROW = ("Picture 1 is a real street: the ground floor of a tall granite-clad residential tower on a tree-lined main road "
       "in Taipei. Picture 2 shows the real red sign of the hearing aid store. Keep the building facade, granite pillars, "
       "wall lamps, trees and the order of the storefronts exactly as in Picture 1. From left to right: two neighboring "
       "Yuanta Bank storefronts, each with its blue sign with the white Chinese characters 「元大銀行」 and an orange "
       "flower pattern, kept exactly as in Picture 1; then the middle shop, which must become the hearing aid store from "
       "Picture 2: replace its dark sign 「閎大通訊」 and the colorful LED banner with the red sign from Picture 2 "
       "(S-shaped logo and the Chinese name 「睿聲助聽器」), above a glass door; then the optical shop with its blue sign "
       "「中天眼鏡」 and round logo kept exactly as in Picture 1, with a clean glass window and no posters; then the "
       "building's tall recessed lobby entrance between thick granite columns on the right. ")
jobs = [
    ("r3d_st_row_day", 11, [f"{E}/out_row_full_old.jpg", f"{E}/out_front.jpg"], ROW +
     "Early morning before the banks open: both bank storefronts have their gray metal rolling shutters pulled all the "
     "way down; the hearing aid store is open with warm white light inside. " + NO + "Soft morning sunlight. Realistic "
     "street photograph, sharp focus."),
    ("r3d_st_row_day_b", 23, [f"{E}/out_row_full_old.jpg", f"{E}/out_front.jpg"], ROW +
     "Early morning before the banks open: both bank storefronts have their gray metal rolling shutters pulled all the "
     "way down; the hearing aid store is open with warm white light inside. " + NO + "Soft morning sunlight. Realistic "
     "street photograph, sharp focus."),
    ("r3d_st_row_night", 11, [f"{E}/out_row_full_old.jpg", f"{E}/out_front.jpg"], ROW +
     "Night: street lamps; the red sign lit; the hearing aid store's own rolling shutter pulled halfway down with warm "
     "light inside; both banks and the optical shop closed with their shutters down, their signs softly lit. " + NO +
     "Realistic night street photograph, sharp focus."),
    ("r3d_st_bank_front", 11, [f"{E}/out_yuanta_pair.jpg", f"{E}/out_front.jpg"],
     "Picture 1 is a real street: two neighboring Yuanta Bank storefronts and, on the right, a shop. Picture 2 shows the "
     "real red sign of the hearing aid store. Keep the granite facade, pillars, wall lamps and both blue bank signs with "
     "the white Chinese characters 「元大銀行」 and the orange flower pattern exactly as in Picture 1. Both banks are "
     "closed: gray metal rolling shutters pulled all the way down over their glass fronts. Replace the dark sign "
     "「閎大通訊」 of the shop on the right with the red sign from Picture 2 (S-shaped logo and 「睿聲助聽器」); that shop "
     "is the hearing aid store, open, glass door, warm white light inside, no posters. " + NO +
     "Early morning, soft sunlight. Realistic street photograph, sharp focus."),
    ("r3d_st_left", 11, [f"{E}/out_left_lobby.jpg"],
     "Picture 1 is a real street in Taipei: the ground floor of a tall granite residential tower. Keep everything as in "
     "Picture 1: on the left the bank storefront with its green sign 「合作金庫銀行」; in the middle the building's tall "
     "recessed two-storey main entrance between thick granite columns with carved round medallions at their bases and "
     "glass doors, with a terrace projecting above the entrance; on the right the jewelry shop with its sign "
     "「宏記鑽石」 and its gray rolling shutters pulled down. The gold building name characters above the entrance are "
     "removed, leaving plain granite. " + NO + "Early morning, soft sunlight. Realistic street photograph, sharp focus."),
]
for i, (jid, seed, imgs, prompt) in enumerate(jobs):
    json.dump({"id": jid, "kind": "edit", "card": "any", "seed": seed, "width": 1280, "height": 720,
               "image_paths": imgs, "prompt": prompt,
               "_purpose": "drama01 街景參考圖 v3d（11-16 john 追加照片：雙併元大、宏記鑽石、合作金庫、兩個大樓入口）"},
              open(f"{Q}/{440 + i}_{jid}.json", "w"), ensure_ascii=False, indent=1)
    print(f"{Q}/{440 + i}_{jid}.json")
