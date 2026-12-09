"""11-27 19:2x john：「沒事的話就從現在開始做額外新增的工作」→ 普發加碼活動的春節版照片（耶誕版 queue_xmas_1127.py 之後接著用，一月起換）。
鏡頭和耶誕版一一對應（cn01＝xm01 取貨、cn02＝xm02 一起看表單、cn03＝xm03 店長一人），只換年節裝飾，海報程式直接換照片。
拍法照 queue_klein3_web_1124.py（FLUX.3 klein、店長本人照只當參考、門市櫃檯實景照），規則一樣：
  店長無細紋斑點、只有店長在櫃檯後、一位長輩＋年輕家人、表單空白、沒有字和品牌、白袍沒有繡字。
  在櫃檯的長輩還沒配助聽器 → 畫面裡沒有人戴助聽器（避開耳朵重畫）。
年節裝飾要節制：櫃檯一角一盆小金桔、一盤橘子、背景模糊的紅燈籠、一枝梅花；**沒有春聯、福字、生肖**，燈籠和紅包都素面不寫字（字一律由程式排）。
cn03 店長拿的是素面紅包（配 D1「聽力紅包袋」）。
構圖配合 campaign_poster_1127.py 的三種裁切（A4 1.77:1、FB 1.93:1、LINE 2.48:1）：人在中間偏右、頭在畫面中上段，左邊是小樹和模糊的門市。
用法：/home/john/studio/venv/bin/python queue_cny_1127.py [--dry] [--only cn01]"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from queue_klein3_web_1124 import Q, RECEPT, SEEDS, SLIDE, ONLY_MGR, mgr, store  # noqa: E402

XMAS = ("It is the Lunar New Year season: at the far left end of the white counter stands a small potted kumquat tree full of little "
        "orange fruits with a few small plain red ribbons tied on its branches, and beside it a small white plate of fresh mandarin "
        "oranges. A slender branch of pink plum blossoms stands in a plain white vase, and a pair of small round red paper lanterns with "
        "no writing hangs softly blurred in the background. The decorations are minimal and elegant: no couplets, no Chinese characters, "
        "no fu characters, no zodiac animals, no gold lettering, no signs, no text on any decoration. ")
FRAME = ("The people are in the center and right part of the frame with their heads in the upper-middle of the picture and some space "
         "above them; the left part of the frame shows the small kumquat tree and the softly blurred reception area. ")
WALL = "The red wall behind them is a smooth, deeply blurred plain red surface with no sign or text. "


def shots():
    s = {}
    # 取貨：把綁紅緞帶的紙袋交給長輩（＝「耶誕禮物先帶回家」）
    s["cn01"] = mgr(store(4, "reception area with a red feature wall behind a white angled counter") + XMAS
                    + "The manager stands behind the white counter and, with a bright gentle smile, hands a small plain kraft-paper gift bag "
                    "tied with a red satin ribbon bow across the counter to a delighted elderly Taiwanese man in his 70s with neat gray hair and "
                    "a warm red knit cardigan, who stands in front of the counter, seen from the side, receiving it with both hands. His "
                    "daughter in her early 40s with shoulder-length dark hair and a cream sweater stands close beside him, smiling warmly with "
                    "one hand on his shoulder. The bag has no writing. The picture contains exactly one elderly person. "
                    + WALL + ONLY_MGR + FRAME, [RECEPT], SLIDE)
    # 全家一起決定：長輩和兒子在櫃檯看空白表單
    s["cn02"] = mgr(store(4, "reception area with a red feature wall behind a white angled counter") + XMAS
                    + "The manager stands behind the white counter, leaning forward slightly and pointing gently at a form lying on the counter. "
                    "An elderly Taiwanese woman in her 70s with short gray hair and a soft dark green cardigan and her son in his early 40s in a "
                    "navy sweater stand together in front of the counter, seen from the side, smiling; the son holds the form so his mother can "
                    "see it. The form shows only faint blank lines and empty boxes. Beside them on the counter sits a small kraft-paper gift bag "
                    "tied with a red satin ribbon. The picture contains exactly one elderly person. " + WALL + ONLY_MGR + FRAME, [RECEPT], SLIDE)
    # 店長一人：拿著素面紅包看鏡頭（D1 聽力紅包袋；LINE、首頁輪播備用）
    s["cn03"] = mgr(store(3, "reception area with a red feature wall behind a white angled counter") + XMAS
                    + "A waist-up shot of the manager standing behind the white counter, facing the camera with a warm, welcoming smile, holding "
                    "up a plain red envelope with a thin gold border in both hands at chest height; the envelope is completely plain, with no "
                    "characters, no writing and no pattern on it. "
                    "She stands in the center-right of the frame; the left part shows the small kumquat tree and the softly blurred reception "
                    "area. She is the only person in the picture. " + WALL, [RECEPT], SLIDE, n_mgr=2)
    return s


def main():
    dry = "--dry" in sys.argv
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    n = 0
    for i, (k, (imgs, prompt, (w, h))) in enumerate(shots().items()):
        if only and k not in only:
            continue
        assert len(imgs) <= 4, k
        for p in imgs:
            assert os.path.exists(p), p
        for ab, seed in SEEDS.items():
            jid = f"cny_{k}_{ab}"
            f = f"{Q}/9941{i:02d}{ab}k_{jid}.json"
            if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026*/{jid}"):
                continue
            j = {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 70,
                 "image_paths": imgs, "prompt": prompt, "width": w, "height": h,
                 "note": "11-27 john：普發加碼活動春節版海報照片（耶誕版之後接著用；campaign_poster_1127.py 用）"}
            n += 1
            if dry:
                print(jid, w, h, len(imgs), len(prompt))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
