"""11-23 14:0x 首頁輪播門市兩張重拍（hp04 幫設定、hp05 兌換）。
第 1 次（queue_h3_hero_1123.py）的問題：hp04_a 店長耳朵戴了助聽器、四張都看不出誰在櫃檯外（規則：櫃檯裡只有店長）。
→ 站位寫死：櫃檯在畫面右邊、店長獨自在櫃檯後面正對鏡頭；長輩和 m01 在櫃檯前（靠鏡頭這側），側身 3/4 朝店長；
  只寫長輩戴助聽器、店長和 m01 耳朵是空的。店長用第 3 版參考圖。weight 60。用法：python3 queue_h3_hero2_1123.py [--dry]"""
import glob, json, os, sys
import queue_h3_v5_1122 as v5
import queue_h3_hero_1123 as h1
from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
R3 = "/home/john/studio/web/refs_mgr3_1123/mgr_front.png"
SEEDS = {"a": 3311, "b": 5521}
STAGE = ("The white reception counter stands in the right part of the picture. <Subject 1> stands alone behind the counter on its far side, "
         "facing the camera. On the near side of the counter, closest to the camera, {elder} and <Subject 2> stand side by side in front of "
         "the counter, turned three-quarters toward <Subject 1> so their faces are seen in three-quarter view; nobody else is behind the counter. ")
EARS = ("Only the {who} wears a hearing aid; <Subject 1>'s ears are bare with nothing in them, and <Subject 2>'s ears are bare with nothing in them. ")


def shots():
    out = {}
    rd, rr = v5.h3o.ROOM["rec"]
    for k, who, elder, act, tgt in (
        ("hp04", "grandmother", "a graceful Taiwanese grandmother in her early 70s " + h1.ELDER[0] + " and a soft beige blouse",
         "<Subject 1> leans forward over the counter with a patient smile and points gently at a plain black smartphone that the grandmother "
         "holds up on the counter top, the screen facing the grandmother; the grandmother smiles as she learns, and <Subject 2>, her "
         "granddaughter in a plain cream knit sweater, rests a hand on her shoulder, smiling. The back of the phone is plain matte black.",
         "helping a grandmother set up a phone across the reception counter, while <Subject 2> looks on"),
        ("hp05", "grandfather", "a delighted Taiwanese grandfather in his early 70s " + h1.ELDER[1] + " and a light blue shirt",
         "Across the counter top, <Subject 1> hands a small plain kraft-paper gift bag with rope handles to the grandfather, who receives it "
         "with both hands and a big smile; <Subject 2>, his granddaughter in a plain cream knit sweater, stands beside him clapping softly, "
         "her face fully visible.",
         "handing a small gift bag across the reception counter to a delighted grandfather, while <Subject 2> claps")):
        png, d, r, w = h1.ha(3, 3, who)
        out[k] = ([R3, h1.M01, png, v5.RECEPT], v5.h3o.shot(
            [v5.MGR.format(n=1), h1.M01_DEF.format(n=2, s=2), d, rd.format(n=4).replace("<Subject 2>", "<Subject 4>")],
            f"The target image shows <Subject 1> {tgt}.",
            [v5.MGR_REL, h1.M01_REL.format(s=2), r, rr.replace("<Subject 2>", "<Subject 4>")],
            [STAGE.format(elder=elder) + act + " " + w, EARS.format(who=who),
             "The picture contains exactly one elderly person. " + h1.HERO, v5.SKIN5, v5.h3o.STYLE, v5.h3o.HANDS, v5.h3o.CLEAN]))
    return out


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, (k, (imgs, prompt)) in enumerate(shots().items()):
        for ab in "ab":
            jid = f"h3hero2_{k}_{ab}"
            f = f"{Q}/99310{i}{ab}h_{jid}.json"
            if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*"):
                continue
            j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": SEEDS[ab], "weight": 60, "image_paths": imgs, "prompt": prompt,
                 "width": 2752, "height": 1536, "requires": REQ, "note": "11-23 首頁輪播門市重拍（站位寫死、只有長輩戴助聽器）"}
            n += 1
            if dry:
                print(jid, len(prompt)); continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1); os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
