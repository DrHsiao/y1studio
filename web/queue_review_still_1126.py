"""11-26 john「先做 A 的兩種樣式給我看」：官網好評分享插圖改「不放人物」的試做（A2 無人水彩小物）。
現在 145 張是 11-08 SDXL 水彩人物圖（6 種固定場景輪流、兩長輩同框、店員不像店長、虛構客人放在真實評論旁）→ 提案改成沒有人的水彩小物。
試做 3 則評論 × 2 種子（FLUX.3 klein，今晚夜班；Picture 1＝門市實景照，只當櫃檯、色調參考，不公開）：
- #99 定期保養提醒、#204 從聽力檢查到調整、#178 對小朋友有耐心。
規則：沒有人、沒有手和臉、沒有字和品牌；助聽器不入鏡（乾燥盒蓋著）。
用法：/home/john/studio/venv/bin/python queue_review_still_1126.py [--dry] [--redo]"""
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
R = "/home/john/studio/series/drama01/assets/refs/store_interior"
RECEPT, AUDIO = f"{R}/in_reception.jpg", f"{R}/in_audiometer.jpg"
SEEDS = {"a": 404, "b": 1717}

STYLE = ("A soft hand-painted watercolor illustration with light pencil outlines on textured white paper, gentle warm daylight, "
         "pastel blue, cream and soft wood tones, calm, tidy and airy, plenty of white space. ")
RULES = ("Absolutely no people: no person, no hands, no arms, no faces, no silhouettes, no reflections of people. "
         "No text, no letters, no numbers, no logos, no signs, no brand names anywhere. ")
BG = ("Picture 1 is a photo of the shop interior: use it only for the white counter, the colors and the calm light, painted loosely and "
      "softly out of focus in the background; do not copy any sign or text from it. ")

SCENES = {
    "rv99": (RECEPT, "Close-up still life on the white shop counter: a small closed round drying case for hearing aids in matte white, "
                     "a tiny soft cleaning brush, a neatly folded light blue cloth, a small desk calendar with a blank page, and a small cup "
                     "of tea with a little steam. "),
    "rv204": (AUDIO, "Still life on a white counter in a quiet hearing test room: a pair of grey over-ear test headphones with a coiled cable, "
                     "a clipboard with a blank light grid chart and a pen, and a small glass of water; a soft window of a sound booth far behind. "),
    "rv178": (RECEPT, "A cozy corner of the shop beside the white counter: a small light wooden child's stool, an open picture book lying on it "
                      "showing only simple pastel pictures of a bird and a tree with no words, a small cream plush bear sitting next to it, "
                      "and three crayons. "),
}


# 11-26 23:1x 第二輪（--redo）：第一輪用門市實景照當參考，rv99_a、rv178_a/b 把牆上的人像海報和人也畫進來、rv99 桌曆冒亂碼數字
# → 改拿第一輪最乾淨的 rv204_a 當畫風參考（不再用實景照），特寫構圖、背景只留牆面水彩暈染；桌曆換成服務鈴（＝保養提醒）。
STYLE_REF = "/mnt/hdd/studio/output/20261126/rv204_a/f_00001_.png"
BG2 = ("Picture 1 is a watercolor painting: paint a new picture in exactly the same watercolor style, paper texture, pencil lines and "
       "palette, with the same plain white counter and softly washed pale walls; nothing else from Picture 1. ")
RULES2 = RULES + ("The background is only a soft plain watercolor wash of pale wall: no posters, no framed pictures, no photos, "
                  "no shelves of products, no bottles with labels, no windows with people outside. ")
SCENES2 = {
    "rv99": (STYLE_REF, "Close-up still life on the white counter: a small closed round drying case for hearing aids in matte white, "
                        "a small brass service desk bell, a tiny soft cleaning brush, a neatly folded light blue cloth, and a small cup "
                        "of tea with a little steam. "),
    "rv178": (STYLE_REF, "Close-up of a cozy corner beside the white counter: a small light wooden child's stool, an open picture book lying "
                         "on it showing only simple pastel pictures of a bird and a tree with no words, a small cream plush bear sitting "
                         "next to it, and three crayons. "),
}
SEEDS2 = {"c": 2626, "d": 3131}


def main():
    dry = "--dry" in sys.argv
    redo = "--redo" in sys.argv
    n = 0
    scenes, seeds, bg, rules, pre = (SCENES2, SEEDS2, BG2, RULES2, "962") if redo else (SCENES, SEEDS, BG, RULES, "961")
    for key, (ref, scene) in scenes.items():
        for tag, seed in seeds.items():
            j = {"id": f"{key}_{tag}", "kind": "edit_klein3", "card": "any", "seed": seed, "image_paths": [ref],
                 "prompt": bg + STYLE + scene + rules, "width": 1248, "height": 832,
                 "note": "11-26 好評分享插圖 A2 試做：無人水彩小物" + ("（第二輪）" if redo else "")}
            name = f"{pre}{n}_{j['id']}.json"
            n += 1
            if dry:
                print(name, os.path.basename(ref), j["prompt"][:90])
                continue
            f = f"{Q}/{name}"
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"排好 {n} 件" if not dry else "（試跑）")


if __name__ == "__main__":
    main()
