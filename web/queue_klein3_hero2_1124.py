"""11-24 13:4x john：「門市櫃檯兩張仍然不像店長本人，用 FLUX.3 重拍，不要用 H3 的改」；隨後「hp05 勉強，hp04 不行」。
原因（k3w_hp04_a／hp05_a）：店長側臉、低頭看手機或客人，臉只有約 220 像素 → FLUX.3 認不出本人的臉型。
清晨 k3m 測試像本人的共同點：臉正對鏡頭、閉嘴微笑、臉夠大、柔光＋雜誌人像調色（k3m C 版）。
這輪構圖：店長在右邊、離鏡頭較近、胸口以上，臉轉向鏡頭（微側、兩眼都看得到）、閉嘴微笑；客人在店長左前方、櫃檯外，側身或背對鏡頭。
參考圖：本人三張（只當參考、不公開）＋門市櫃檯實景照。不用任何 H3 產出。hp04 拍 5 個種子、hp05 拍 3 個（現在的 hp05 a 當備用）。
用法：/home/john/studio/venv/bin/python queue_klein3_hero2_1124.py [--dry]"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import queue_klein3_web_1124 as kw  # noqa: E402

LIGHT_B = ("Lighting: a large soft overcast-window light from the front-left with gentle fill from the right, low contrast, so the light on her face "
           "is evenly diffused with no hot spots. ")
STYLE_C = ("Shot on a full-frame camera with an 85mm lens, natural color grading like a real editorial portrait in a magazine, true-to-life slightly "
           "muted skin tones, not a beauty filter. ")
FACE = ("The manager is the main subject: she stands behind the white counter on the right side of the frame, closer to the camera than the "
        "customers, framed from the chest up, and her face is large and sharp, about one third of the frame height. Her body is angled slightly "
        "toward the customers but her face is turned toward the camera in a slight three-quarter view with both eyes clearly visible; she looks "
        "at the camera with a gentle, relaxed closed-lip smile. ")
SCENE = {
    "hp04": ("An elderly Taiwanese woman in her 70s with short gray hair and a soft beige blouse stands in front of the counter, a little farther "
             "from the camera, slightly left of the manager, seen from the side, smiling as she looks down at a smartphone she holds in both "
             "hands; the phone's screen faces her. " + kw.PHONE + "The manager rests one hand on the counter and points gently toward the phone "
             "with the other hand. Her granddaughter of about 20 with long black hair stands beside the grandmother, one hand on her back, "
             "smiling at the phone. "),
    "hp05": ("A delighted elderly Taiwanese man in his 70s with neat gray hair and a light blue shirt stands in front of the counter, a little "
             "farther from the camera, slightly left of the manager, seen from the side, reaching out with both hands to receive a small plain "
             "kraft-paper gift bag with rope handles that the manager holds out across the counter with one hand. His granddaughter of about "
             "20 stands beside him, smiling and clapping softly. The bag is completely plain. "),
}
SEEDS = {"hp04": (1717, 2024, 5151, 8080, 9393), "hp05": (1717, 2024, 5151)}


def prompt(k):
    return (kw.ident(3) + kw.LOOK + kw.store(4, "reception area with a red feature wall behind a white angled counter")
            + FACE + SCENE[k] + "The red wall is a smooth, deeply blurred plain red surface. The picture contains exactly one elderly person. "
            + kw.ONLY_MGR + kw.RIGHT_HERO + kw.SKIN + LIGHT_B + STYLE_C + kw.CLEAN)


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, (k, seeds) in enumerate(SEEDS.items()):
        for seed in seeds:
            jid = f"k3w2_{k}_{seed}"
            f = f"{kw.Q}/99310{i}{seed}k_{jid}.json"
            if glob.glob(f"{kw.Q}/*_{jid}.json*") or glob.glob(f"{kw.Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
                continue
            imgs = [kw.M1, kw.M2, kw.M3, kw.RECEPT]
            for p in imgs:
                assert os.path.exists(p), p
            w, h = kw.HERO
            j = {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 72, "image_paths": imgs, "prompt": prompt(k),
                 "width": w, "height": h, "note": "11-24 john：門市櫃檯兩張不像店長（hp04 不行、hp05 勉強）→ FLUX.3 重拍：臉轉向鏡頭、臉放大"}
            n += 1
            if dry:
                print(jid, w, h, len(imgs), len(j["prompt"]))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
