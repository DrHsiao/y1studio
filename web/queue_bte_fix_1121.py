"""11-21 john：「兩段式修圖也先試做幾張」——FLUX.2 [dev] 戴耳背型 13 張只有 x08 對（機身畫在耳朵前面、旁人也戴）。
第一段（這支）：拿第一版成品當 Picture 1，FLUX.2 只把畫錯的助聽器修掉（其他照原圖），耳朵變乾淨。
第二段：series/drama01/tools/ha_composite.py 把真的商品照（ha_ric_beige.png）貼在耳廓後面、耳廓蓋回上面（bte_composite_1121.py）。
i04 爺爺本來就戴對，只修掉小女孩耳朵上多的那個，不做第二段。
weight 36：排在 FLUX.3 Klein 測試（35）前面，讓我邊合成邊等。用法：python3 queue_bte_fix_1121.py [--dry]"""
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
O = "/mnt/hdd/studio/output/20261121"
KEEP = ("Edit Picture 1 and keep everything else exactly the same: the same people, faces, expressions, hair, skin, clothing, "
        "hands, pose, objects, background, lighting, colors and framing. ")
TAIL = " Do not add anything new. No text anywhere."
FIX = {
    "p01": ("promo3_p01_f2d_a", "Only remove the hearing aid and its thin wire from the elderly woman's ear, so her ear is completely bare and natural, "
                                "with normal skin and gray hair around it."),
    "p03": ("promo3_p03_f2d_a", "Only remove the hearing aid, its hook and its wire from the elderly man's ear, so his ear is completely bare and natural, "
                                "with normal skin and gray hair around it."),
    "x17": ("web6_x17_f2d_a", "Only remove the hearing aid, its wire and the earpiece hanging outside the elderly man's ear, so his ear is completely "
                              "bare and natural, with normal skin and gray hair around it."),
    "x14": ("web6_x14_f2d_a", "Only remove the hearing aid and its wire from the elderly woman's ear, and remove the small device from the young girl's "
                              "ear, so both of their ears are completely bare and natural."),
    "i04": ("web6_i04_f2d_a", "Only remove the small device from the ear of the little girl in the middle (long black hair, beige sweater), so her ear "
                              "is bare and natural. The grandfather keeps his hearing aid exactly as it is."),
}


def main():
    dry = "--dry" in sys.argv
    for i, (key, (src, what)) in enumerate(FIX.items()):
        m = json.load(open(f"{O}/{src}/meta.json"))
        j = {"id": f"bte1_{key}", "kind": "edit_flux2dev", "card": "5717", "seed": int(m["seed"]), "weight": 36,
             "image_paths": [f"{O}/{src}/f_00001_.png"], "prompt": KEEP + what + TAIL, "width": 1600, "height": 900,
             "note": f"11-21 兩段式修耳背型第一段：{src} 修掉畫錯的助聽器"}
        f = f"{Q}/975{i:02d}af_{j['id']}.json"
        if dry:
            print(os.path.basename(f), j["seed"], j["prompt"][:120])
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {len(FIX)} 件")


if __name__ == "__main__":
    main()
