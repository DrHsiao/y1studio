"""11-29 john「店長造型統一用 FLUX.3 a 組」→ 連續劇店長 canon 換成 a 組：正面直接用 a 組（kmgr_greet_a／kmgr_counter_a），
另做左右四分之三側（給之後的正式集數當參考）。參考：a 組兩張＋店長本人正面照（臉型基準），淺灰背景、胸口以上。"""
import sys
sys.path.insert(0, "/home/john/studio/knowledge")
sys.path.insert(0, "/home/john/studio/web")
from queue_flux3_assets_1128 import Q, exists, put  # noqa: E402
from queue_klein3_web_1124 import M1, SKIN, LIGHT, CLEAN  # noqa: E402
O = "/mnt/hdd/studio/output/20261128"
A1, A2 = f"{O}/kmgr_greet_a/f_00001_.png", f"{O}/kmgr_counter_a/f_00001_.png"
BASE = ("Picture 1 and Picture 2 show the shop manager, and Picture 3 is a real snapshot of the same woman. Make a new photo of exactly the same "
        "woman as in Picture 1 and Picture 2: the same face, the same short glossy black hair cut just below the jawline with soft side-swept "
        "bangs, light natural makeup, the same crisp plain white lab coat over a plain navy blue top with nothing printed or embroidered on it. "
        "A head-and-shoulders portrait against a plain light gray studio background, {view}, lips gently closed in a calm, warm smile. "
        + SKIN + LIGHT + CLEAN)
VIEWS = {"34l": "her head and body turned in a three-quarter view toward the left side of the picture, eyes looking slightly left of the camera",
         "34r": "her head and body turned in a three-quarter view toward the right side of the picture, eyes looking slightly right of the camera"}
import glob
A1 = sorted(glob.glob(f"{O}/kmgr_greet_a/f_*.png"))[-1]; A2 = sorted(glob.glob(f"{O}/kmgr_counter_a/f_*.png"))[-1]
n = 0
for i, (k, v) in enumerate(VIEWS.items()):
    for ab, seed in {"a": 404, "b": 1717}.items():
        jid = f"kcanon_{k}_{ab}"
        if exists(jid):
            continue
        put(f"{Q}/9984{i}{ab}k_{jid}.json", {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 50,
            "image_paths": [A1, A2, M1], "prompt": BASE.format(view=v), "width": 1024, "height": 1024,
            "note": "11-29 連續劇店長 canon 換 FLUX.3 a 組：四分之三側"}, False)
        n += 1
print("排進佇列", n, "件")
