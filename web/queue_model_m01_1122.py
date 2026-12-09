"""11-22 23:3x john（經 john-33 轉達）：工作室新增一位固定出場的年輕女生模特兒（m01），讓她多多出場。
**原創角色**：粉專 #50 那張是 Pexels 真人照片（px-5538620），不能放進參考圖、也不追求長得像她（肖像權、Pexels 授權禁止暗示背書）。
只取受歡迎的風格要素：20 出頭台灣女生、及胸深棕直長髮（髮尾稍亮）、有瀏海、淡妝暖橘眼妝、自然親切；
低頭往下看、嘴角微笑、像抓拍；深藍／黑色羅紋無袖高領素面上衣；白色有線耳機；自然光、戶外綠樹淺景深；胸口以上、下面留標題區。
做法（H3，john 11-22 定：只用 H3）：
  --a：正面定裝照 4 個種子（參考圖只給一張色票，H3 一定要一張圖）→ 我挑一張當長相基準 → 存 /home/john/studio/models/m01/m01_front.png
  --b：拿正面當 Picture 1（完全保留長相）做 左 3/4、右 3/4、招牌照（低頭聽耳機、戶外散景、直式 4:5、下面留 1/3）各 2 張
用法：python3 queue_model_m01_1122.py --a|--b [--dry]"""
import glob
import json
import os
import sys

from queue_h3_test_1121 import REQ

Q = "/mnt/hdd/studio/queue"
SWATCH = "/mnt/hdd/studio/web/bte2/swatch_cream.png"
M = "/home/john/studio/models/m01"
FRONT = f"{M}/m01_front.png"
SEEDS = {"a": 7101, "b": 8202, "c": 9303, "d": 1404}

LOOK = ("an original character, a Taiwanese woman of about 22 with a fresh, friendly and natural look: an oval face with soft cheeks, "
        "gentle almond-shaped dark brown eyes with soft natural double eyelids, softly arched natural brows, a small straight nose and "
        "naturally full lips; straight dark-brown hair that falls to her chest, slightly lighter toward the ends, with soft see-through "
        "bangs; light natural makeup with a warm peach-orange eyeshadow; clear, even, natural skin with fine real texture")
TOP = "a plain navy ribbed sleeveless high-neck knit top with no text, logo or pattern"
STYLE = ("Natural, true-to-life colors, soft natural light, real photographic detail, crisp focus on her eyes. Her hands, if visible, are "
         "natural with five fingers. Everything she wears is plain, with no text or logos.")


def job(jid, imgs, prompt, seed, w, h, w8, note):
    return {"id": jid, "kind": "edit_h3", "card": "5717", "seed": seed, "weight": w8, "image_paths": imgs, "prompt": prompt,
            "width": w, "height": h, "requires": REQ, "note": note}


def stage_a():
    p = ("The soft cream color in <Picture 1> is <Subject 1>. "
         f"The target image is a clean head-and-shoulders character reference portrait of {LOOK}, wearing {TOP}. "
         "<Subject 1> serves as a weak reference for the plain studio background color. "
         "She faces the camera straight on with a gentle, relaxed closed-lip smile, her eyes looking at the camera, shoulders square, "
         "against a plain seamless light cream studio background. Soft, even frontal light, 85mm portrait lens. " + STYLE)
    for ab in "abcd":
        yield job(f"m01_front_{ab}", [SWATCH], p, SEEDS[ab], 1536, 2048, 60, "11-22 模特兒 m01 正面定裝照（原創角色）")


def stage_b():
    assert os.path.exists(FRONT), "先挑好正面定裝照"
    keep = ("The young woman in <Picture 1> is <Subject 1>. ")
    rel = ("<Subject 1> is partially preserved; her facial identity, face shape, eyes, brows, nose, lips, hairstyle, hair color, bangs, "
           "makeup and age remain exactly the same, while her pose, head angle, expression, lighting and setting change. ")
    shots = {
        "34l": ("The target image is a head-and-shoulders character reference portrait of <Subject 1> turned three-quarters to her left. " + rel +
                f"She wears {TOP}, against a plain seamless light cream studio background, with a gentle relaxed smile. Soft even light, 85mm lens. ",
                1536, 2048),
        "34r": ("The target image is a head-and-shoulders character reference portrait of <Subject 1> turned three-quarters to her right. " + rel +
                f"She wears {TOP}, against a plain seamless light cream studio background, with a gentle relaxed smile. Soft even light, 85mm lens. ",
                1536, 2048),
        "sig": ("The target image is a candid outdoor lifestyle photo of <Subject 1> listening to music with wired earphones. " + rel +
                f"She wears {TOP} and plain white wired earphones in both ears, the thin white cable falling down in front of her. She tilts her "
                "head down slightly, her eyes looking down, with a soft, relaxed smile at the corners of her mouth, as if listening closely; "
                "she does not look at the camera. Chest-up close-up in a vertical 4:5 frame: her face sits in the upper middle of the frame and "
                "the lower third of the frame is her top and soft background, calm and uncluttered. Background: green trees outdoors with soft, "
                "shallow-depth-of-field bokeh, gentle natural daylight. ",
                1728, 2160),
    }
    for k, (p, w, h) in shots.items():
        for ab in "ab":
            yield job(f"m01_{k}_{ab}", [FRONT], keep + p + STYLE, SEEDS[ab], w, h, 59, f"11-22 模特兒 m01 定裝照 {k}（照正面保留長相）")


def main():
    dry = "--dry" in sys.argv
    gen = stage_a() if "--a" in sys.argv else stage_b() if "--b" in sys.argv else sys.exit(__doc__)
    n = 0
    for i, j in enumerate(gen):
        f = f"{Q}/990{i:02d}h_{j['id']}.json"
        if glob.glob(f"{Q}/*_{j['id']}.json*") or glob.glob(f"{Q}/done/*_{j['id']}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{j['id']}"):
            continue
        n += 1
        if dry:
            print(os.path.basename(f), j["width"], j["height"])
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
