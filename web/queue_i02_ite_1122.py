"""11-22 13:0x i02（首頁輪播 2：到府配戴，Qwen-Image-2.1 版）：店長手上捏著一顆大的米色耳背機貼在阿嬤耳朵前面
→ 依 john「耳背式外露太多都是錯誤…戴耳內型」要改。FLUX.2 修圖兩種寫法各 2 個種子：
  s＝手上那顆換成很小的膚色耳內式（指尖捏著、在耳道口正要放進去）
  t＝手放空、指尖輕碰耳朵外緣（像 x07 g 版），之後 ite_comp 在耳窩合成耳內式
挑好的只把耳朵＋手那一塊貼回 2752 原圖（其他保留 Qwen 原畫質）。weight 23（x08 重拍之後、web7 之前）。
用法：python3 queue_i02_ite_1122.py [--dry]"""
import glob
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
SRC = sorted(glob.glob("/mnt/hdd/studio/output/2026112?/web6_i02_q21_a/f_00001_.png"))[-1]
KEEP = ("Edit Picture 1 and keep everything else exactly the same: the same people, faces, expressions, hair, skin, clothing, "
        "pose, objects, background, lighting, colors and framing. ")
WHAT = {
    "s": ("Only change the hearing aid that the woman in the white coat holds at the elderly woman's ear: replace the large beige device "
          "with one tiny custom in-the-ear hearing aid, a small smooth skin-tone shell no bigger than a fingertip, held between her thumb "
          "and index fingertip right at the opening of the elderly woman's ear, about to place it in. Nothing sits behind or above the ear."),
    "t": ("Only change the hand of the woman in the white coat near the elderly woman's ear: her hand is empty and her fingertips gently "
          "touch the outer rim of the elderly woman's ear, checking the fit. Remove the beige hearing aid completely, so the elderly "
          "woman's ear is bare and natural, with nothing on it, behind it or above it."),
}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, (v, what) in enumerate(WHAT.items()):
        for ab, sd in (("a", 2301), ("b", 4401)):
            jid = f"i02fix_{v}_{ab}"
            f = f"{Q}/9757{i}{ab}f_{jid}.json"
            if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
                continue
            j = {"id": jid, "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 23, "image_paths": [SRC],
                 "prompt": KEEP + what + " Nobody else wears a hearing aid. No text anywhere.", "width": 1600, "height": 900,
                 "note": "11-22 i02 耳背機外露 → 改耳內式（只貼回耳朵＋手）"}
            n += 1
            if dry:
                print(os.path.basename(f))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
