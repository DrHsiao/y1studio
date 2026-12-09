"""11-29 店長換臉正式版（校準結果：以原圖為底 init_denoise 0.85 保得住姿勢又往 a 組靠；0.92 最像但側臉頭髮輪廓會變、貼回有疊影）
→ 19 鏡各做 d85、d92（種子 404），逐鏡挑。工作 id：k3b_<鏡>_d85／d92。"""
import sys
sys.path.insert(0, "/home/john/studio/series/drama01/tools")
sys.path.insert(0, "/home/john/studio/knowledge")
from mgr_k3a_swap_1129 import MGR, PROMPT, REF, SIZE, W  # noqa: E402
from queue_flux3_assets_1128 import Q, exists, put  # noqa: E402
n = 0
for i, key in enumerate(MGR):
    for d in (0.85, 0.92):
        jid = f"k3b_{key}_d{int(d * 100)}"
        if exists(jid):
            continue
        put(f"{Q}/9983{i:02d}{int(d * 100)}k_{jid}.json",
            {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": 404, "weight": 72, "image_paths": [f"{W}/in/{key}.png"] + REF,
             "prompt": PROMPT, "width": SIZE, "height": SIZE, "init_denoise": d,
             "note": f"11-29 john「店長造型統一用 FLUX.3 a 組」正式版：{key} 以原圖為底 denoise {d}"}, False)
        n += 1
print("排進佇列", n, "件")
