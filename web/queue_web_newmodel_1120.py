"""11-20 john：「直接用建議的方式處理單人、多人互動」→ 官網 15 張店長照用新模型重拍（11-19 夜班比較的結論，頁面 RPP3mHjA）。
- 店長單人照 → FLUX.2 [dev] FP8（edit_flux2dev），1600×900（比 1280 大、不靠 RealESRGAN 放大；定稿用 Lanczos）。
- 多人互動照 → Qwen-Image-2.1 INT8（edit_qwen21），原生 2K 2752×1536。
參考圖、提示詞照官網目前那一版（finish_web.PICKS 的工作），跟比較時一樣；不修膚。每張兩個種子（原本的＋404）。
20:5x john：「全部採用FLUX.2直接開始做一版」→ 15 張全部 FLUX.2 [dev]（多人互動也是）、每張一版（原本的種子）。
（單人 FLUX.2／多人 Qwen-2.1、各兩版的舊排法留在 queue_web_newmodel_1120.py.bak-split）
明早審：臉 1:1 和網站尺寸、手、假字 → 給 john 看過才換上線。用法：python3 queue_web_newmodel_1120.py [--dry]"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finish_web as fw  # noqa: E402

Q = "/mnt/hdd/studio/queue"
O = "/mnt/hdd/studio/output"
SINGLE = ["w01", "w02", "w03", "w04", "w05", "w06", "w07", "x01", "x04", "x05", "x12"]
MULTI = ["i02", "i03", "x07", "x16"]
KEEP = ("image_paths", "prompt", "note")


def main():
    dry = "--dry" in sys.argv
    n = 0
    for gi, (keys, kind, tag, w, h) in enumerate(((SINGLE + MULTI, "edit_flux2dev", "f2d", 1600, 900),)):
        for k, key in enumerate(keys):
            m = json.load(open(glob.glob(f"{O}/2026111[89]/{fw.PICKS[key][0]}/meta.json")[0]))
            for si, seed in enumerate((int(m["seed"]),)):          # 一版
                j = {"id": f"web4_{key}_{tag}_{'ab'[si]}", "kind": kind, "card": "5717", "seed": seed,
                     "image_paths": m["image_paths"], "prompt": m["prompt"], "width": w, "height": h,
                     "note": f"11-20 john：店長照新模型重拍（{kind}，同 {m['id']} 的參考圖＋提示詞，不修膚）"}
                f = f"{Q}/97{gi}{k:02d}{'ab'[si]}_{j['id']}.json"
                n += 1
                if dry:
                    print(os.path.basename(f), kind, w, h, seed, [p.split('/')[-1] for p in m["image_paths"]])
                    continue
                json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
                os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
