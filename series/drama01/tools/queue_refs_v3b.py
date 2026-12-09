"""參考圖 v3b（11-16 06:2x）：v3 正面圖頭髮對了，但臉看起來仍約 40 歲 → 年輕化版本。
參考照換順序：mgr_ref3（微笑、瀏海散下來、最年輕）排第一；提示詞明寫無法令紋、無眼袋。"""
import json
Q = "/mnt/hdd/studio/queue"
R = "/home/john/studio/series/drama01/assets/refs"
MGR = [f"{R}/manager/src/mgr_ref3_34smile.jpg", f"{R}/manager/src/mgr_ref2_front_2024.jpg",
       f"{R}/manager/src/mgr_ref1_front_2024.jpg"]
WHO = ("Pictures 1, 2 and 3 show the same real woman; Picture 1 is the most accurate likeness. She is 35 years old. Keep "
       "her exact identity: the same face shape, eyes, eyebrows, nose, mouth and skin tone. Hair exactly like Picture 1: "
       "short black hair just below the jawline, side-parted, soft side-swept bangs falling across her forehead, loose and "
       "natural. Make her look like a fresh, energetic 35-year-old: smooth even skin, full cheeks, bright eyes, no smile "
       "lines, no nasolabial folds, no under-eye bags, no forehead lines. ")
COAT = ("She wears a clean white doctor's lab coat over a simple dark navy top, with no name tag, no logo and no text. "
        "Realistic photograph, natural skin texture, soft bright window light, sharp focus.")
jobs = [
    ("r3b_mgr_front_a", 11, WHO + "Head-and-shoulders portrait, front view, warm natural smile, plain soft off-white background. " + COAT),
    ("r3b_mgr_front_b", 23, WHO + "Head-and-shoulders portrait, front view, gentle smile, plain soft off-white background. " + COAT),
    ("r3b_mgr_34l", 11, WHO + "Head-and-shoulders portrait in three-quarter view, her face turned toward her left, friendly "
     "expression, plain soft off-white background. " + COAT),
    ("r3b_mgr_34r", 11, WHO + "Head-and-shoulders portrait in three-quarter view, her face turned toward her right, friendly "
     "expression, plain soft off-white background. " + COAT),
]
for i, (jid, seed, prompt) in enumerate(jobs):
    json.dump({"id": jid, "kind": "edit", "card": "any", "seed": seed, "width": 864, "height": 1152, "image_paths": MGR,
               "prompt": prompt, "_purpose": "drama01 店長參考圖 v3b 年輕化（11-16 john：店長 35 歲）"},
              open(f"{Q}/{420 + i}_{jid}.json", "w"), ensure_ascii=False, indent=1)
    print(f"{Q}/{420 + i}_{jid}.json")
