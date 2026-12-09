"""11-23 14:5x 首頁門市兩張（h3hero2_hp04_a、hp05_a）：站位對了，但人物佔滿畫面、客人在左半邊 → 放首頁會被左側遮罩蓋到。
→ H3 往外延伸（outpaint）：原圖縮到 55% 放右下，左邊和上面先補模糊延伸色，請 H3 把模糊區變成清楚的店內（紅牆延伸、白天花板、
左邊明亮的等候區），人物、臉、手、手機、助聽器、櫃檯、大小位置都不變。Picture 2＝店長第 3 版參考圖保臉。weight 62。"""
import glob, json, os, sys
import cv2
import numpy as np
from queue_h3_test_1121 import REQ
import queue_h3_v5_1122 as v5

Q = "/mnt/hdd/studio/queue"
INP = "/mnt/hdd/studio/input"
R3 = "/home/john/studio/web/refs_mgr3_1123/mgr_front.png"
W, H, S = 2752, 1536, 0.55


def canvas(jid, out):
    im = cv2.imread(sorted(glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}/*.png"))[-1])
    sm = cv2.resize(im, (round(W * S), round(H * S)), interpolation=cv2.INTER_AREA)
    sh, sw = sm.shape[:2]
    x0, y0 = W - sw, H - sh
    c = cv2.copyMakeBorder(sm, y0, 0, x0, 0, cv2.BORDER_REPLICATE)       # 底：原圖邊緣顏色往左、往上延伸（不放大整張＝沒有人影）
    c = cv2.GaussianBlur(c, (0, 0), 90)
    m = np.zeros((H, W), np.float32); m[y0:, x0:] = 1
    m = cv2.GaussianBlur(m, (0, 0), 25); m[y0 + 60:, x0 + 60:] = 1      # 接縫柔化，原圖主體完整
    big = c.copy(); big[y0:, x0:] = sm
    c = (big * m[..., None] + c * (1 - m[..., None])).astype(np.uint8)
    cv2.imwrite(out, c)


PROMPT = ("The hearing-aid shop reception scene in <Picture 1> is <Subject 1>; its people stand in the lower right part of the frame and the "
          "areas to their left and above them are soft blurred filler. The woman in the white lab coat in <Picture 2> is <Subject 2>, the same "
          "person as the woman in the white lab coat in <Picture 1>. The target image is a sharp, natural, wide photograph of the same scene "
          "seen from farther away. <Subject 1> is partially preserved; the people, their faces, hairstyles, clothing, poses, hands, the phone, "
          "the gift bag, the hearing aid, the white counter, and their exact size and position in the frame remain exactly the same, while the "
          "blurred filler areas change into a sharp, natural continuation of the bright shop interior: the deep red feature wall continues to "
          "the left and up to a plain white ceiling with soft recessed lights, and the left half of the picture shows a bright, clean, uncluttered "
          "waiting area with a light gray sofa, a small green plant and a large window with soft daylight. <Subject 2> serves as the reference "
          "for the face of the woman in the white lab coat. The people occupy only the lower right part of the picture and the left half is calm "
          "open space with nothing important in it. " + v5.h3o.CLEAN)


def main():
    n = 0
    for i, src in enumerate(("h3hero2_hp04_a", "h3hero2_hp05_a")):
        name = f"heroext_{src.split('_')[1]}_canvas.png"
        canvas(src, f"{INP}/{name}")
        for ab, seed in (("a", 4401), ("b", 6603)):
            jid = f"h3heroext_{src.split('_')[1]}_{ab}"
            f = f"{Q}/99320{i}{ab}h_{jid}.json"
            if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*"):
                continue
            j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": seed, "weight": 62, "image_paths": [f"{INP}/{name}", R3],
                 "prompt": PROMPT, "width": W, "height": H, "requires": REQ, "note": f"11-23 首頁門市照往外延伸（{src}）"}
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1); os.rename(f + ".edit", f); n += 1
    print("排進佇列", n, "件")


if __name__ == "__main__":
    main()
