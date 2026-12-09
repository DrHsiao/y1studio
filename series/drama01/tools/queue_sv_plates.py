"""門外鏡頭的「乾淨底圖」（john 11-16 09:02 街景截圖 → clean_streetview.py → assets/refs/store_exterior/sv/）。
排在星期二 GPU 時段最前面（650 開頭，比店內重拍 700～749 早）；做完我挑好，門外 8 鏡＋2 段動態都拿同一組底圖當 Picture 1。
底圖規則（settings.md）：睿聲招牌照真實；元大銀行、中天眼鏡照真名；櫥窗不貼海報、無促銷布條、無價格、無門牌。
用法：python3 queue_sv_plates.py [--dry]"""
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
SV = "/home/john/studio/series/drama01/assets/refs/store_exterior/sv"
ROW, SIGN_REF, CORNER, LANE = f"{SV}/sv19_row_mid.jpg", f"{SV}/sv25_front.jpg", f"{SV}/sv19_corner_r.jpg", f"{SV}/sv19_lane_r.jpg"
CLEAN = (" Remove all small blue map icons, blurred patches, smudges and door numbers. No posters, no promotional "
         "banners, no prices, no watermark. Realistic live-action film still, Taiwan, 35mm lens, subtle film grain, "
         "sharp focus.")
ROW_EDIT = ("Picture 1 is a street-level photo of a row of shops on the ground floor of a granite residential tower on a "
            "wide main road in Taipei. Picture 2 shows the real hearing aid shop with its red sign 「睿聲助聽器 中正門市」 "
            "and red circular S logo. Edit Picture 1 only: replace the closed shop in the middle (grey metal shutter and a "
            "blurred sign, between the second blue bank sign and the optical shop) with the hearing aid shop from "
            "Picture 2: the red sign 「睿聲助聽器 中正門市」 with the red circular S logo, a clean glass door and glass "
            "windows. Remove the promotional banner and posters from the optical shop window so that only its blue sign "
            "「中天眼鏡」 with the round blue-and-white logo remains. Keep everything else exactly the same: the two blue "
            "bank signs 「元大銀行」 with the orange flower, granite columns, wall lamps, the tall lobby entrance on the "
            "right, street trees, parked scooters and bicycles, brick-paved sidewalk, camera angle.")
PLATES = [
    ("sv_plate_row_day", [ROW, SIGN_REF], ROW_EDIT + " Bright clear early morning, soft low sunlight; the hearing aid "
     "shop's shutter fully raised with a bright red-and-white interior; the banks and the optical shop open." + CLEAN),
    ("sv_plate_row_night", [ROW, SIGN_REF], ROW_EDIT + " Late at night after closing: the two banks and the optical "
     "shop have their grey metal shutters fully down; the hearing aid shop's metal shutter is half down with warm "
     "light from inside; street lamps on, dark night sky, quiet, no pedestrians." + CLEAN),
    ("sv_plate_corner", [CORNER], "Picture 1 is the corner of a granite residential tower (tall arched entrance) where "
     "an old Taipei lane turns off a wide main road; old five-story apartment buildings line the lane. Clean up the "
     "photo: early morning with low warm sunlight, quiet, a few parked scooters. Keep the buildings, the arched "
     "entrance, the lane, the traffic sign shapes, the green-painted bike lane and the camera angle exactly the same. "
     "Make any shop sign text unreadable." + CLEAN),
    ("sv_plate_lane", [LANE], "Picture 1 is the entrance of an old Taipei lane seen from the main road: old "
     "four-to-six-story apartment buildings with iron window bars and air conditioners, small shops on the far corner, "
     "a crosswalk and a green-painted bike lane. Clean up the photo: early morning with low warm sunlight slanting "
     "into the lane, quiet, a few parked scooters, potted plants. Keep the buildings and the camera angle exactly the "
     "same. Make all shop sign text unreadable." + CLEAN),
]
BASE = 650


def main():
    dry = "--dry" in sys.argv
    jobs = []
    for pid, refs, prompt in PLATES:
        variants = (("a", 11), ("b", 22)) if pid.startswith("sv_plate_row") else (("a", 11),)
        for v, seed in variants:
            jobs.append({"id": f"{pid}_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": refs,
                         "prompt": prompt, "width": 1280, "height": 720, "note": "11-16 john 街景截圖 → 門外底圖"})
    for k, j in enumerate(jobs):
        missing = [p for p in j["image_paths"] if not os.path.exists(p)]
        assert not missing, f"{j['id']} 參考圖不見了：{missing}"
        if not dry:
            json.dump(j, open(f"{Q}/{BASE + k}_{j['id']}.json", "w"), ensure_ascii=False, indent=1)
    print(f"{'（試算）' if dry else ''}排進佇列 {len(jobs)} 件：" + "、".join(j["id"] for j in jobs))


if __name__ == "__main__":
    main()
