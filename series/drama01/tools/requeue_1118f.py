"""11-18 13:3x john：「後面的幾張分鏡愈來愈粗糙」
第 4 集選用的多半是第一輪（提示詞短、只給直式小圖），沒有像第 1 集那樣反覆重拍。
1) 重拍（Qwen e／f＋FLUX.3 klein k）：mt04 s06 s07 s09 s10 s11（新提示詞在 queue_mt02_04.py）
2) 只修一處（畫面其他不動，跟托盤一樣用修圖模型，種子 55／66）：
   mt03 s01 紙袋上的卡通印花 → 素面牛皮紙袋；mt03 s04 店長白袍胸口有字 → 素面；mt04 s02「涼掉的茶」卻在冒煙 → 去掉熱氣
用法：python3 requeue_1118f.py [--dry]"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
from requeue_1118 import shot  # noqa: E402
from requeue_1118c import VARS, put  # noqa: E402

REDO = [("mt04", "s06"), ("mt04", "s07"), ("mt04", "s09"), ("mt04", "s10"), ("mt04", "s11")]
KEEP = "Keep this exact photo unchanged: the same people, faces, poses, clothes, background, lighting, framing and colors. Change only one thing: "
FIX = {
    "mt03_s01": ("mt03_s01_b", "the two paper shopping bags she holds become plain brown kraft paper bags with no print at all: no pictures, no drawings, no logos, no text."),
    "mt03_s04": ("mt03_s04_b", "the white lab coat of the woman on the right becomes a plain white coat with nothing on it: no logo, no badge, no embroidery, no text."),
    "mt04_s02": ("mt04_s02_b", "the glass of tea is half a cup of tea that has gone cold: remove all the steam above it. Nothing else changes."),
}


def src(job):
    return (sorted(glob.glob(f"/mnt/hdd/studio/output/20261117/{job}/f_*.png")) + sorted(glob.glob(f"/mnt/hdd/studio/output/20261118/{job}/f_*.png")))[-1]


def main():
    dry = "--dry" in sys.argv
    n = 0
    for k, (ep, sid) in enumerate(REDO):
        refs, prompt = shot(ep, sid)
        assert all(os.path.exists(p) for p in refs), refs
        for v in "efk":
            seed, kind = VARS[v]
            j = {"id": f"{ep}_{sid}_{v}", "kind": kind, "card": "any", "seed": seed, "image_paths": refs, "prompt": prompt,
                 "width": 1280, "height": 720, "retouch": m1.RETOUCH, "note": "11-18 john：後面幾張愈來愈粗糙 → 定稿當場景參考圖重拍"}
            put(j, f"234{k}{v}_{j['id']}.json", dry)
            n += 1
    for k, (key, (job, what)) in enumerate(FIX.items()):
        for v, seed in (("x1", 55), ("x2", 66)):
            j = {"id": f"{key}_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": [src(job)],
                 "prompt": KEEP + what + m1.NOTEXT, "width": 1280, "height": 720, "note": "11-18 只修一處，其他不動"}
            put(j, f"233{k}{v}_{j['id']}.json", dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
