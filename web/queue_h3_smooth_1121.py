"""11-21 22:1x john：「主要是細紋的部份，好好描述應該可以撫平吧？」→ H3-Image 細紋測試第 2 輪。
第 1 輪（queue_h3_test_1121.py，h3t_*）沿用 FLUX.2 的提示詞：一長串「no crow's feet, no under-eye lines…」否定句，
又寫了「real skin texture with fine pores」。H3 用 cfg 1（負面提示不起作用），否定句裡的詞反而可能把細紋叫出來，
4MP 畫布又會把皮膚紋理畫得很細 → 11 張店長臉 9 張有細紋。
這輪只改皮膚那一段：拿掉毛孔、真實紋理和所有「no 細紋」否定句，改用正面描述（約 32 歲、眼周嘴角平滑緊緻、柔光正面打光）。
其他文字、參考圖、種子跟第 1 輪完全相同，方便逐張比。只拍有店長臉的 6 個鏡頭。
weight 15：排在今晚 FLUX.2 補拍（25～30）和 x07 Qwen 版（20）之後。用法：python3 queue_h3_smooth_1121.py [--dry]"""
import json
import os
import re
import sys

from queue_h3_test_1121 import REQ, SRC, Q, src_job

SKIN = ("The woman in the white lab coat has exactly the face of the woman in her reference picture ({ref}) and looks about 32 years old: "
        "smooth, firm, even and youthful skin, especially around her eyes and mouth, as smooth as in her reference picture; clear bright eyes; "
        "a gentle natural smile with relaxed eyes. Soft, even, frontal beauty lighting on her face, like a premium skincare advertisement, "
        "with a soft satin-matte finish. Everyone else looks healthy and well cared for. ")


def smooth(prompt, key):
    if key == "x05":   # 只換臉：「…to the woman shown in Picture 2, with natural, realistic skin: … no shine. 」
        p = re.sub(r", with natural, realistic skin:.*?(?=Each person has exactly)", ". " + SKIN.format(ref="Picture 2"), prompt, flags=re.S)
    else:              # 「Everyone looks … no shine. 」整段換掉
        p = re.sub(r"Everyone looks fresh and healthy.*?no shine\. ?", SKIN.format(ref="Picture 1"), prompt, flags=re.S)
    assert p != prompt and "fine lines" not in p and "pores" not in p and "crow" not in p, key
    return p


def main():
    dry = "--dry" in sys.argv
    n = 0
    for gi, (key, jid) in enumerate(SRC.items()):
        m = src_job(jid)
        prompt = smooth(m["prompt"], key)
        for ab, seed in (("a", int(m["seed"])), ("b", int(m["seed"]) + 2000)):
            j = {"id": f"h3s_{key}_{ab}", "kind": "edit_h3", "card": "5717", "seed": seed, "weight": 15,
                 "image_paths": m["image_paths"], "prompt": prompt, "width": 2752, "height": 1536, "requires": REQ,
                 "note": f"11-21 H3 細紋測試第 2 輪：跟 h3t_{key}_{ab} 同參考圖／種子，皮膚改正面描述"}
            f = f"{Q}/976{gi:02d}{ab}h_{j['id']}.json"
            n += 1
            if dry:
                if ab == "a":
                    print(f"== {key}", seed, "\n", prompt[-700:])
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
