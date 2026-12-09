"""11-29 店長換臉校準：第一版（整張重畫）姿勢位置跑掉、貼回有疊影 → 改「以原圖為底只重繪一部分」（studio_night edit_klein3 init_denoise）。
先用 mt01 s04（正側臉）、mt03 s05（正面）各試重繪強度 0.45／0.60／0.75，挑出保得住姿勢又像 a 組的強度，再排 19 鏡。"""
import sys
sys.path.insert(0, "/home/john/studio/series/drama01/tools")
sys.path.insert(0, "/home/john/studio/knowledge")
from mgr_k3a_swap_1129 import PROMPT, REF, SIZE, W  # noqa: E402
from queue_flux3_assets_1128 import Q, exists, put  # noqa: E402
n = 0
for i, key in enumerate(("mt01_s04", "mt03_s05")):
    for j, d in enumerate((0.45, 0.60, 0.75)):
        jid = f"k3t_{key}_d{int(d * 100)}"
        if exists(jid):
            continue
        put(f"{Q}/9981{i}{j}k_{jid}.json",
            {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": 404, "weight": 73, "image_paths": [f"{W}/in/{key}.png"] + REF,
             "prompt": PROMPT, "width": SIZE, "height": SIZE, "init_denoise": d,
             "note": f"11-29 店長換臉校準：{key} 以原圖為底 denoise {d}"}, False)
        n += 1
print("排進佇列", n, "件")
