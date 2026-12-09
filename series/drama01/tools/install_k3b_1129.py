"""11-29 店長換臉定稿：照 edits/mgr_k3a_1129/picks.json 把 out/k3b_<鏡>_<版>.png 換進 picks/mtNN/sNN.png（舊圖 → sNN.png.bak-1129，
已經有 .bak-1129 就不再覆蓋，保留最原始那張）。用法：/home/john/studio/venv/bin/python install_k3b_1129.py [--dry]"""
import json
import os
import shutil
import sys

D = "/mnt/hdd/studio/series/drama01"
W = f"{D}/edits/mgr_k3a_1129"
picks = {k: v for k, v in json.load(open(f"{W}/picks.json")).items() if not k.startswith("_")}
dry = "--dry" in sys.argv
for key, v in picks.items():
    m, s = key.split("_")
    src, dst = f"{W}/out/k3b_{key}_{v}.png", f"{D}/picks/{m}/{s}.png"
    assert os.path.exists(src), src
    bak = dst + ".bak-1129"
    print(f"{key}：{v} → {dst}{'（舊圖已備份過）' if os.path.exists(bak) else ''}")
    if dry:
        continue
    if not os.path.exists(bak):
        shutil.copy2(dst, bak)
    shutil.copy2(src, dst)
print(f"{'（試算）' if dry else ''}換了 {len(picks)} 鏡")
