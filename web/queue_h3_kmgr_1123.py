"""11-23 15:1x john：「衛教影片中站在櫃檯裡的店長怪怪的，請重拍」＝knowledge/assets/brand/mgr_reception.png（11-15 舊圖：店長很小、櫃檯比例太大像貼上去、右邊有男客背影）。
→ H3：店長第 3 版參考圖＋門市櫃檯參考（weak reference，紅牆模糊＝不畫招牌字）。版面照衛教影片標題頁：左上是標題面板、下面字幕、右上店名 →
店長站右半邊、腰上入鏡、櫃檯在腰高、雙手輕放櫃檯、正對鏡頭微笑；左半邊是模糊的明亮店內。2752×1536 → 1280×720。weight 64。"""
import glob, json, os
import queue_h3_v5_1122 as v5
from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
R3 = "/home/john/studio/web/refs_mgr3_1123/mgr_front.png"
rd, rr = v5.h3o.ROOM["rec"]
PROMPT = v5.h3o.shot(
    [v5.MGR.format(n=1), rd.format(n=2)],
    "The target image shows <Subject 1> standing behind the white reception counter of <Subject 2>, warmly welcoming the viewer.",
    [v5.MGR_REL, rr],
    ["A medium shot at eye level from the customer side of the counter. <Subject 1> stands behind the white angled counter in the right half "
     "of the frame, centered at about two thirds of the picture width, visible from the waist up, with both hands resting lightly on the "
     "counter top and a warm, welcoming closed-lip smile, looking at the camera. The counter top is at her waist height with natural, "
     "realistic proportions, and she stands close to it. The deep red feature wall behind her is softly blurred and plain. The left half of the "
     "picture shows the softly blurred, bright, tidy shop interior with nothing important in it, and the lower part of the frame is the plain "
     "white front of the counter. She is the only person in the picture.", v5.SKIN5, v5.h3o.STYLE, v5.h3o.HANDS, v5.h3o.CLEAN])


def main():
    n = 0
    for ab, seed in (("a", 2101), ("b", 4202), ("c", 6303), ("d", 8404)):
        jid = f"h3kmgr_rec_{ab}"
        f = f"{Q}/99330{ab}h_{jid}.json"
        if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*"):
            continue
        j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": seed, "weight": 64, "image_paths": [R3, v5.RECEPT], "prompt": PROMPT,
             "width": 2752, "height": 1536, "requires": REQ, "note": "11-23 衛教影片標題頁店長櫃檯照重拍（john：怪怪的）"}
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1); os.rename(f + ".edit", f); n += 1
    print("排進佇列", n, "件")


if __name__ == "__main__":
    main()
