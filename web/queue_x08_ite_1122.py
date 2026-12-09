"""11-22 10:0x x08（阿嬤照鏡子、孫女陪）：耳背型外露太多（john：「真的不行就換耳內式」）。
兩段式修不掉耳塞（bte1c a 留細管和耳塞、b 耳朵位置跑掉；bte1d 第二次修 a 變粗糙、b 耳朵變形）→ FLUX.2 重拍，直接寫膚色耳內式。
參考圖 ha_ite.png（深灰），提示詞要它只借形狀、顏色改膚色。weight 24（排在 H3 那批後面）。用法：python3 queue_x08_ite_1122.py [--dry]
12:5x 改：FLUX.2 在 8 張「加耳內式」全畫成大顆糖豆 → ite 版沒跑就移到 queue/hold/x08_ite_1122/；
改拍 web6_x08_bare_*＝右耳朝鏡頭、什麼都不戴（參考圖只放一張奶油色色票，FLUX.2 edit 一定要一張圖），之後 ite_comp_1122.py 合成耳內式。"""
import glob
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
ITE = "/home/john/studio/series/drama01/assets/refs/products/ha_ite.png"
PROMPT = ("Picture 1 shows the shape of a small custom in-the-ear hearing aid. An elderly Taiwanese woman in her 70s (short gray hair, soft lilac "
          "cardigan) sits by a bright window at home holding a small hand mirror, smiling at her reflection; her granddaughter of about 20 "
          "(long black hair) sits close beside her, leaning in and smiling at the mirror too. The elderly woman's right ear faces the camera. "
          "She wears one tiny custom in-the-ear hearing aid shaped like Picture 1 but in a soft skin-tone beige that matches her ear: it sits "
          "snugly inside the bowl of her right ear at the ear canal opening, discreet and almost invisible. The rest of her ear, the area above "
          "and behind her ear and her cheek are bare and natural. Nobody else wears a hearing aid. There is only one elderly person in the picture. "
          "Composition for a wide website banner: the people are in the right half of the frame; the left third is a calm, softly blurred part "
          "of the scene with open space. Warm lifestyle photography, soft natural window light, 50mm lens, natural true-to-life colors, crisp "
          "focus on the faces. Everyone looks healthy and well cared for, with clean, even, softly lit skin. Each person has exactly two hands and "
          "two arms, each hand clearly connected to its own sleeve. Plain walls and surfaces. No readable text anywhere.")


SWATCH = "/mnt/hdd/studio/web/bte2/swatch_cream.png"
BARE = ("Picture 1 is only a plain color swatch of the soft warm cream wall color in the room. An elderly Taiwanese woman in her 70s (short gray "
        "hair neatly tucked behind her ear, soft lilac cardigan) sits by a bright window at home holding a small hand mirror, smiling at her "
        "reflection; her granddaughter of about 20 (long black hair) sits close beside her, leaning in and smiling at the mirror too. The elderly "
        "woman is seen in three-quarter view and her right ear faces the camera: the whole ear is clearly visible, bare and natural, with nothing "
        "on it, in it, behind it or around it. Nobody wears a hearing aid, earphones or earrings. There is only one elderly person in the picture. "
        "Composition for a wide website banner: the people are in the right half of the frame; the left third is a calm, softly blurred part "
        "of the scene with open space. Warm lifestyle photography, soft natural window light, 50mm lens, natural true-to-life colors, crisp "
        "focus on the faces. Everyone looks healthy and well cared for, with clean, even, softly lit skin. Each person has exactly two hands and "
        "two arms, each hand clearly connected to its own sleeve. Plain walls and surfaces. No readable text anywhere.")


def main():
    dry = "--dry" in sys.argv
    n = 0
    for ab, sd in (("a", 11), ("b", 1311)):
        j = {"id": f"web6_x08_bare_{ab}", "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 24, "image_paths": [SWATCH],
             "prompt": BARE, "width": 1600, "height": 900, "note": "11-22 x08 重拍：右耳朝鏡頭不戴（之後程式合成耳內式）"}
        f = f"{Q}/9756{ab}f_{j['id']}.json"
        if glob.glob(f"{Q}/*_{j['id']}.json*") or glob.glob(f"{Q}/done/*_{j['id']}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{j['id']}"):
            continue
        n += 1
        if dry:
            print(os.path.basename(f), sd)
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
