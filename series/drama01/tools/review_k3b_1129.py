"""11-29 店長換臉審片：每鏡一列＝原圖頭部｜d85 頭部｜d92 頭部（臉框 1.8 倍見方、放大到 300，找痣／細紋／貼回疊影）
＋ d85 全景縮圖（看整體）。用法：/home/john/studio/venv/bin/python review_k3b_1129.py mt01[,mt02…] > 輸出 jpg 路徑"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, "/home/john/studio/series/drama01/tools")
from mgr_k3a_swap_1129 import FACES, MGR, W  # noqa: E402

D = "/mnt/hdd/studio/series/drama01"
eps = sys.argv[1].split(",")
out = sys.argv[2] if len(sys.argv) > 2 else f"/root/.claude/jobs/e9e70263/tmp/review_{'_'.join(eps)}.jpg"
rows = []
for key in MGR:
    m, s = key.split("_")
    if m not in eps:
        continue
    orig = cv2.imread(f"{D}/picks/{m}/{s}.png")
    x, y, w, h, _ = FACES[key]["faces"][MGR[key]]
    pad = max(w, h) * 0.9
    x0, y0, x1, y1 = int(max(0, x - pad)), int(max(0, y - pad)), int(x + w + pad), int(y + h + pad)
    tiles = [cv2.resize(orig[y0:y1, x0:x1], (300, 300), interpolation=cv2.INTER_CUBIC)]
    full = None
    for v in ("d85", "d92"):
        p = f"{W}/out/k3b_{key}_{v}.png"
        if os.path.exists(p):
            im = cv2.imread(p)
            tiles.append(cv2.resize(im[y0:y1, x0:x1], (300, 300), interpolation=cv2.INTER_CUBIC))
            if v == "d85":
                full = cv2.resize(im, (533, 300), interpolation=cv2.INTER_AREA)
        else:
            tiles.append(np.full((300, 300, 3), 128, np.uint8))
    tiles.append(full if full is not None else np.full((300, 533, 3), 128, np.uint8))
    row = np.hstack(tiles)
    cv2.putText(row, key, (6, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 3)
    cv2.putText(row, key, (6, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    for i, lab in enumerate(("orig", "d85", "d92")):
        cv2.putText(row, lab, (300 * i + 230, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    rows.append(row)
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(out)
