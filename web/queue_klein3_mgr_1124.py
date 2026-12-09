"""11-24 06:5x john：「感覺 FLUX.3 是最貼近店長實際的面貌，但臉部光澤不自然。我們單跑一次 FLUX.3 針對臉部的問題解決看一次」。
FLUX.3 klein（edit_klein3，最多 4 張參考圖）：本人照片集三張當臉部參考（drama01 refs/manager/src，只當參考、不公開），不做事後修膚（11-19 有 retouch 0.35）。
反光三種解法（累加）：A 霧面底妝提示詞　B ＋大面積柔光、低反差打光　C ＋真實雜誌人像調色（不是美顏濾鏡）
兩種畫面：正面半身（米白背景，之後當參考照）、櫃檯（門市紅牆模糊＋白櫃檯）。各 2 個種子＝12 張。weight 72。"""
import glob, json, os
import queue_h3_v5_1122 as v5

Q = "/mnt/hdd/studio/queue"
SRC = "/home/john/studio/series/drama01/assets/refs/manager/src"
PHOTOS = [f"{SRC}/mgr_ref1_front_2024.jpg", f"{SRC}/mgr_ref2_front_2024.jpg", f"{SRC}/mgr_ref3_34smile.jpg"]
ID = ("Picture 1, Picture 2 and Picture 3 are real casual snapshots of the same Taiwanese woman: keep her real face exactly as in these "
      "photos, her slim oval face, high cheekbones, narrow chin and jawline, eye shape and double eyelids, eyebrows, slender nose, lips and the "
      "shape of her smile; ignore her casual clothes, hair styling and the backgrounds of these photos. ")
LOOK = ("In the new photo her short glossy black hair is neatly cut just below the jawline with soft side-swept bangs, light natural makeup, and "
        "she wears a crisp, perfectly plain white lab coat over a plain navy blue top, with nothing printed, sewn or embroidered on it. ")
SKIN_A = ("Her skin has a soft matte finish like a light powder foundation: no shine, no glare, no oily or wet look, no specular highlights or "
          "bright reflective patches on her forehead, nose, cheekbones or chin; even, smooth skin with a subtle real skin texture; no wrinkles, "
          "no fine lines around her eyes or mouth, no spots, no eye bags. Not glossy, not plastic, not airbrushed. ")
LIGHT_B = ("Lighting: a large soft overcast-window light from the front-left with gentle fill from the right, low contrast, so the light on her face "
           "is evenly diffused with no hot spots. ")
STYLE_C = ("Shot on a full-frame camera with an 85mm lens, natural color grading like a real editorial portrait in a magazine, true-to-life slightly "
           "muted skin tones, not a beauty filter. ")
SCENE = {
    "front": ("A clean professional head-and-shoulders portrait: she faces the camera straight on with a gentle, relaxed closed-lip smile, eyes "
              "calm and open. Plain seamless light cream studio background. ", PHOTOS, 1152, 1536),
    "counter": ("Picture 4 is the shop reception area with a red feature wall behind a white angled counter; render the red wall as a smooth, "
                "deeply blurred plain red surface with no sign or text. She stands alone behind the white counter, visible from the waist up, both "
                "hands resting lightly on the counter top, smiling warmly at the camera; she stands in the right half of the frame and the left "
                "half is the softly blurred bright shop interior. ", PHOTOS + [v5.RECEPT], 1536, 864),
}
VAR = {"A": SKIN_A, "B": SKIN_A + LIGHT_B, "C": SKIN_A + LIGHT_B + STYLE_C}
n = 0
for i, (v, skin) in enumerate(VAR.items()):
    for scene, (desc, imgs, w, h) in SCENE.items():
        for ab, seed in (("a", 404), ("b", 1717)):
            jid = f"k3m_{v}_{scene}_{ab}"
            f = f"{Q}/99350{i}{scene[0]}{ab}k_{jid}.json"
            if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*"):
                continue
            p = ID + LOOK + desc + skin + "No readable text, no logos, no watermark."
            j = {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 72, "image_paths": imgs, "prompt": p,
                 "width": w, "height": h, "note": "11-24 john：FLUX.3 最像店長、但臉部光澤不自然 → 只測 FLUX.3 臉部反光三種解法（不修膚）"}
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1); os.rename(f + ".edit", f); n += 1
print("排進佇列", n, "件")
