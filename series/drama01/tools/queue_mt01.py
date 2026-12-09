"""小劇場 mt01《嘴硬的客人》分鏡＋動態排進工作室佇列（john 11-15「好」）。
每鏡兩個版本（種子 11、22）給 john 挑；動態鏡（7、9）用 a 版接著拍 720p。
畫面規則（rules.md）：說話只拍背影／側臉／遠景；不放品牌海報、價格、其他文字（招牌「睿聲助聽器 中正門市」保留）。
用法：python3 queue_mt01.py [--dry]"""
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
R = "/home/john/studio/series/drama01/assets/refs"
# 11-16 john 定 v3b（35 歲、齊下巴短髮側分瀏海）；v3b 沒有正側面，側臉鏡先用 34l 當長相參考，提示詞照寫 side profile
MGR_FRONT, MGR_PROFILE, MGR_34R = (f"{R}/manager/canon/ch_mgr_front_a.png", f"{R}/manager/canon/ch_mgr_34l.png",
                                   f"{R}/manager/canon/ch_mgr_34r.png")
XY_FULL, XY_34 = f"{R}/xiuying/canon/ch_xiuying_full.png", f"{R}/xiuying/canon/ch_xiuying_34.png"
ST_FRONT, ST_REC, ST_FIT, ST_BOOTH = (f"{R}/store/canon/st2_front.png", f"{R}/store/canon/st2_reception.png",
                                      f"{R}/store/canon/st2_fitting.png", f"{R}/store/canon/st2_booth.png")
# 11-17 john：「每個人都有縐紋和老人斑」「店長都太老」→ 拿掉 subtle film grain／sharp focus（顆粒和銳利被畫成斑點細紋）；
# 這套 Lightning 8 步 cfg=1，負面提示詞沒作用 → 皮膚要求寫在正面提示詞（SKIN）
SKIN = (" Everyone looks fresh and healthy, with smooth, even, clear skin and soft flattering light on the faces: no age "
        "spots, no freckles, no blemishes, no deep wrinkles, no eye bags.")
STYLE = (" Realistic live-action film still, Taiwan, natural soft light, 35mm lens, warm color grading, clean modern "
         "digital cinema image." + SKIN + " No posters, no brand names, no prices, no watermark.")
NOTEXT = " No readable text anywhere."
SIGN = " Keep the red shop sign 「睿聲助聽器 中正門市」 exactly as in the reference; no other readable text."
# 11-17 門外改用 john 街景截圖做的底圖（settings.md「門口街景照實景排」）：門市在花崗岩大樓一樓、大馬路邊，
# 左鄰元大銀行×2、右鄰中天眼鏡、再過去入口二和巷口；門外不是巷子、隔壁沒有早餐店（早餐店在巷子裡）
ST_DAY, ST_NIGHT = f"{R}/store/canon/st3_front_day.png", f"{R}/store/canon/st3_front_night.png"
ST_CORNER, ST_LANE = f"{R}/store/canon/st3_corner.png", f"{R}/store/canon/st3_lane.png"
OUTDOOR = (ST_DAY, ST_NIGHT, ST_CORNER, ST_LANE)
STYLE_OUT = (" Realistic live-action film still, Taiwan, natural light, 35mm lens, warm color grading, clean modern digital "
             "cinema image." + SKIN + " No posters, no prices, no door numbers, no watermark.")
SIGN3 = (" Keep the shop signs 「睿聲助聽器 中正門市」, 「元大銀行」 and 「中天眼鏡」 and the hearing aid shop's glass exactly as "
         "in the reference; no other readable text.")
ROW = ("Picture 1 is the row of shops on the ground floor of a granite residential tower on a wide tree-lined main road "
       "in Taipei: two blue bank signs on the left, the red hearing aid shop sign in the middle, the blue optical shop "
       "sign on the right, then the tower's tall lobby entrance.")
# 11-16 john：「店長設定35歲，你都畫太老」（舊：40s, black hair tied back）
# 11-17 john：「店長依目前已有的照片設定為35歲美女…很年輕漂亮有活力」「老人斑和臉上皺紋都不該有」
MGR = ("the woman in the white doctor's lab coat (a beautiful, bright and energetic Taiwanese woman of 35 who looks young: "
       "slim face, smooth fair skin, light natural makeup, lively eyes, short black hair just below the jawline with "
       "side-swept bangs tucked behind her ears, no name tag)")
XY = ("the elderly Taiwanese woman (early 70s, short gray hair, beige knitted cardigan over a small floral blouse, "
      "kind well-kept face with soft skin)")
# 11-17：ch_xiuying_full 背景是她家（縫紉機房間），店內鏡頭會被帶成住家 → 改用去背版（@ref_xy_plain 做好後定稿成 _plain）
XY_PLAIN = f"{R}/xiuying/canon/ch_xiuying_full_plain.png"
# 11-18：john 的店內實景照（assets/refs/store_interior，可使用；出圖不放海報、品牌、文字）
IN_ENT, IN_REC = f"{R}/store_interior/in_entrance.jpg", f"{R}/store_interior/in_reception.jpg"
HA_RIC, HA_BTE, HA_BOARD = (f"{R}/products/ha_ric_beige.png", f"{R}/products/ha_bte_silver.png",
                            f"{R}/products/ha_board.png")   # 11-17 商品資料庫的真商品照（john：我們有代理可以用）

SHOTS = [
    ("s01", [ST_DAY],
     ROW + " Wide establishing shot of the same street in the early morning, the camera a little further back so the "
     "brick-paved sidewalk and street trees are in view: the hearing aid shop's metal shutter half raised, the banks and "
     "the optical shop still closed with their shutters down. Far down the sidewalk an elderly man pushes a small "
     "vegetable cart toward the lane corner. Low warm sunlight slants across the sidewalk. Quiet and peaceful." + SIGN3),
    # 11-18 13:2x john：「02應該在大馬路上，不是小巷子裡」→ 原本用巷口底圖走進老巷；改大馬路人行道、經過公車站牌、指向門市
    ("s02", [XY_PLAIN, ST_DAY],
     f"Picture 1 shows {XY}. Picture 2 is the row of shops on the ground floor of a granite residential tower on a wide "
     "tree-lined main road in Taipei: two blue bank signs on the left, the red hearing aid shop sign in the middle, the blue "
     "optical shop sign on the right. Medium shot from behind on the wide brick-paved sidewalk of this same main road in the "
     "morning: she walks away from the camera along the sidewalk toward the red hearing aid shop a few doors ahead, unhurried, "
     "holding a clear plastic bag in one hand, passing a bus stop pole at the curb without stopping, and pointing ahead at the "
     "shop's glass door with her other hand. Only her back is visible, her face is not visible. Same clothes and hair as "
     "picture 1. On one side the ground-floor shop fronts of the granite building, on the other side street trees, scooters "
     "parked at the curb and the wide main road with a few cars. This is the main road, not a narrow lane or alley." + SIGN3),
    # 11-17 john：a 是家裡（不該有紅色商標）、b 櫃檯後的人不是店長 → 去背的秀英＋店長參考圖、明講在店裡
    ("s03", [XY_PLAIN, ST_REC, MGR_FRONT],
     f"Picture 1 shows {XY}. Picture 2 is the red and white interior of the hearing aid store. Picture 3 shows {MGR}. "
     "Medium shot inside this store (not a home), camera near the glass entrance looking toward the reception counter of "
     "picture 2: the elderly woman has just walked in and is seen from behind, stopping three steps before the counter, "
     "putting a clear plastic bag down on the waiting bench. Behind the counter stands the woman in the lab coat from "
     "picture 3, looking up at her. Exactly two people. Keep the store layout and colors of picture 2." + NOTEXT),
    # 11-17 john：修理的時候只照背影、不要照機器
    # 11-18：「工作檯＋背影」兩次都畫出整桌機器、還多一個人 → 這鏡不拍修理，改成店長在櫃檯後抬頭微笑（劇本重點是笑）
    # 11-18 09:4x john：「編號04的位置沒有櫃枱」→ c 版前景多一座櫃檯（店裡只有一座）→ 鏡頭放在櫃檯側邊、背後就是紅牆
    ("s04", [MGR_PROFILE, ST_REC],
     f"Picture 1 shows {MGR}. Picture 2 is the reception area of her small hearing aid store. Medium close-up in side "
     "profile: she stands behind the single white angled reception counter, with the red wall and its white logo directly "
     "behind her; she has just lifted her head, her eyes curving into a warm, silent smile toward someone off-screen; she says "
     "nothing. Her hands rest lightly on the counter top, which is clean and empty. The camera is at the side of the counter, "
     "so there is no other counter, table or desk in front of her. Same short black hair as picture 1." + NOTEXT),
    ("s05", [XY_34, ST_REC, MGR_FRONT],
     f"Picture 1 shows {XY}. Picture 2 is the reception counter of a hearing aid store. Picture 3 shows {MGR}. Medium shot: "
     "the elderly woman stands sideways to the counter, chin slightly raised, hands clasped behind her back, stubborn and "
     "proud as if sulking, her lips closed. The woman in the lab coat stands alone behind the counter on the right, "
     "watching her calmly. Exactly two people in the whole frame: the elderly woman and one woman in a lab coat; no "
     "second lab coat anywhere. Keep both identities and clothes." + NOTEXT),  # 11-18 三種模型都畫兩個店長（「右邊只露肩膀和手」＋參考圖→畫兩次）→ 改成店長完整站在櫃檯後
    ("s06", [ST_REC, XY_PLAIN, MGR_FRONT],
     f"Picture 1 is the reception counter of a hearing aid store. Picture 2 shows {XY}. Picture 3 shows {MGR}. Close-up on "
     "the counter: behind the counter the woman in the lab coat, seen from the chest down with her face out of frame, pours warm water "
     "from a thermos into a plain paper cup and sets it on the edge of the counter. In the foreground, seen from behind, the elderly "
     "woman reaches out to take the cup. Exactly two people in the frame: the elderly woman appears only once, in the foreground, "
     "and nobody else stands behind the counter. Gentle and unhurried, store interior softly blurred." + NOTEXT),  # 11-17：a、b 都把秀英畫成兩個（前景背影＋櫃檯後）→ 明講只有兩個人
    ("s07", [ST_REC],
     "Picture 1 is the reception counter of a hearing aid store. Close-up on the counter: an old wooden sewing box in the "
     "foreground with a few colorful threads spilling out and a small brass thimble. Behind it, slightly out of focus, a "
     "framed old yellowed photograph hangs on the wall, showing the same alley decades ago with corrugated iron rooftops "
     "and an old bus stop. Warm nostalgic light, shallow depth of field." + NOTEXT),
    # 11-18：a 多一個店長、b 牆上照片變成四個穿西裝的人（跟 s07 接不上）→ 第 3 張參考圖改用 s07 選定版（牆上就是那張舊照片）
    ("s08", [XY_PLAIN, MGR_34R, "/mnt/hdd/studio/series/drama01/picks/mt01/s07.png"],
     f"Picture 1 shows {XY}. Picture 2 shows {MGR}. Picture 3 shows the store wall with a framed old yellowed photograph "
     "of an old alley. Medium shot from behind: exactly two people, the elderly woman on the left and the woman in the "
     "lab coat on the right, stand side by side with their backs to the camera, looking at this same framed photograph "
     "from picture 3 on the red wall. The elderly woman points at one spot in the photo with one finger; the woman in "
     "the lab coat tilts her head, one elbow resting on the counter. Faces not visible. Warm light." + NOTEXT),
    ("s09", [XY_34, ST_REC],
     f"Picture 1 shows {XY}. Picture 2 is the reception counter of a hearing aid store. Close-up in side profile at the "
     "counter: the corner of her mouth twitches into a small reluctant smile, lips closed; in her fingers she holds a small "
     "brass thimble; beside her hand on the counter sits a paper cup of warm water. Soft smooth skin, store interior "
     "blurred behind." + NOTEXT),
    # 11-17 晚試拍兩版秀英都轉頭看鏡頭 → 改成完全背對
    # 11-17 john：「10 有大問題」（a 跑成家裡、b 店長坐在隔音室裡、秀英正面對著她）→ 位置講清楚：鏡頭在店內大廳
    ("s10", [XY_PLAIN, ST_REC, MGR_FRONT],
     f"Picture 1 shows {XY}. Picture 2 is the reception area of the hearing aid store. Picture 3 shows {MGR}. Medium shot "
     "inside this store's reception area (not a home): in the foreground on the left, the elderly woman stands with "
     "her back fully to the camera, facing a plain white door to the hearing test room with one hand on its handle, "
     "pausing for a moment; we see only the back of her gray head and her cardigan, her face is not visible at all. In the background on the "
     "right, the woman in the lab coat stands behind the reception counter of picture 2, nodding, quietly closing a "
     "drawer. Exactly two people." + NOTEXT),
    ("s11", [MGR_PROFILE, ST_REC],
     f"Picture 1 shows {MGR}. Picture 2 is the inside of a hearing aid store. Close-up in side profile: she looks toward a "
     "closed door off-screen, gently pushing a drawer shut, murmuring to herself with an amused smile. Store interior "
     "softly blurred." + NOTEXT),
    ("s12", [ST_DAY],
     ROW + " Wide shot of the same storefront later in the morning, the sunlight has moved and is brighter. Through the "
     "hearing aid shop's glass door a clear plastic bag sits alone on a waiting bench inside. The banks and the optical "
     "shop next door are now open, a few passers-by on the sidewalk." + SIGN3),
]
CLIPS = [
    ("s07", "Very slow, smooth camera push-in from the old sewing box and brass thimble on the counter toward the framed "
            "yellowed old photograph on the wall. A loose thread stirs slightly. Nostalgic warm light, cinematic, "
            "realistic, shallow depth of field, steady camera."),
    ("s09", "Slow, smooth lateral camera pan from the elderly woman's side profile, the corner of her mouth twitching into "
            "a faint smile, across to the brass thimble in her fingers, then to the rim of the paper cup of warm water. "
            "Realistic, smooth soft skin, soft warm light, steady camera."),
]


# 11-17 john：櫃檯裡不要有店長以外的人跑進去
COUNTER_M = (" Only the woman in the white lab coat may ever be behind the reception counter; every other person stays "
             "outside the counter, on the customer side.")
COUNTER_0 = " Nobody is behind the reception counter."
# 11-18 john：「店裡面目前只有設定店長一個職位，暫時沒有其他員工」（今晚多張背景冒出第二個白袍、一群人）
STAFF = (" She is the only staff member of this small shop: there are no other employees, nobody else wears a white "
         "coat or uniform, and the rest of the store is empty, with no other customers in the background.")
STAFF_0 = " The rest of the store is empty: no staff and no other people in the background."
RETOUCH = 0.85  # studio_night 出圖後自動修膚強度（tools/retouch.py）


def counter_for(refs):
    if not any(r in (ST_REC, ST_FIT) or "/picks/" in r or "/store_interior/" in r for r in refs):   # 11-18：選定版、john 的實景照當場景圖也算店內
        return ""
    # 11-18 早：選定版（/picks/）當場景圖時店長本來就在圖裡 → 也算有店長，不然會加「櫃檯後沒有人」跟提示詞打架
    return COUNTER_M + STAFF if any("/manager/" in r or "/picks/" in r for r in refs) else COUNTER_0 + STAFF_0


def style_for(refs):
    """門外鏡頭（用街景底圖）要保留真實招牌，不能加「no brand names」。"""
    return STYLE_OUT if any(r in OUTDOOR for r in refs) else STYLE


def main():
    dry = "--dry" in sys.argv
    jobs = []
    for sid, refs, prompt in SHOTS:
        for v, seed in (("a", 11), ("b", 22)):
            jobs.append({"id": f"mt01_{sid}_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": refs,
                         "prompt": prompt + counter_for(refs) + style_for(refs), "width": 1280, "height": 720,
                         "retouch": RETOUCH})
    for sid, prompt in CLIPS:
        jobs.append({"id": f"mt01_{sid}_clip", "kind": "i2v", "card": "5717", "image_from": f"mt01_{sid}_a",
                     "seed": 2202, "prompt": "Cinematic live-action film shot, photorealistic. " + prompt,
                     "width": 1280, "height": 720, "length": 81})
    for k, j in enumerate(jobs):
        missing = [p for p in j.get("image_paths", []) if not os.path.exists(p)]
        assert not missing, f"{j['id']} 參考圖不見了：{missing}"
        path = f"{Q}/{300 + k}_{j['id']}.json"
        if not dry:
            json.dump(j, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"{'（試算）' if dry else ''}排進佇列 {len(jobs)} 件：分鏡 {len(SHOTS) * 2} 張、動態 {len(CLIPS)} 段")


if __name__ == "__main__":
    main()
