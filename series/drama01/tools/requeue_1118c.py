"""11-18 09:4x john 審 Version 13：「店內沒有其他人員」（mt01 s11）、「編號02盤中的助聽器不對」（mt03 s02）、
「編號04的位置沒有櫃枱，要不要先把店內平面圖做確認」→ 對照 john 的店內實景照，格局不對的選定版今晚重拍。
每鏡三版：e、f＝Qwen 編輯（種子 55、66），k＝FLUX.3 klein（11-18 試拍 s11 唯一背景沒有別人的）。
早上已排的 4 鏡（requeue_1118b，e、f）補 k 版；mt03 s02 只把托盤清空（修圖），耳內式之後合成。
用法：python3 requeue_1118c.py [--dry]"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
from requeue_1118 import shot  # noqa: E402

REDO = [("mt01", "s04"), ("mt02", "s07"), ("mt02", "s08"), ("mt02", "s10"), ("mt04", "s01"), ("mt04", "s04")]
K_ONLY = [("mt02", "s05"), ("mt03", "s03"), ("mt03", "s05"), ("mt03", "s07")]
VARS = {"e": (55, "edit"), "f": (66, "edit"), "k": (11, "edit_klein3")}
TRAY_SRC = sorted(glob.glob("/mnt/hdd/studio/output/2026111[78]/mt03_s02_a/f_*.png"))[-1]
TRAY_PROMPT = ("Keep this exact photo unchanged: the same two women, faces, hair, hands, clothes, background, framing and "
               "lighting. Change only one thing: the small wooden tray held between their hands is completely empty; "
               "remove the two beige objects lying on it and show the plain wooden tray surface there instead.")


def put(j, name, dry):
    if dry:
        print(name, j["kind"], [os.path.basename(p) for p in j["image_paths"]], j["prompt"][:100])
        return
    f = f"{m1.Q}/{name}"
    json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
    os.rename(f + ".edit", f)


def main():
    dry = "--dry" in sys.argv
    n = 0
    plan = [(ep, sid, "efk") for ep, sid in REDO] + [(ep, sid, "k") for ep, sid in K_ONLY]
    for k, (ep, sid, vs) in enumerate(plan):
        refs, prompt = shot(ep, sid)
        missing = [p for p in refs if not os.path.exists(p)]
        assert not missing, f"{ep}_{sid} 參考圖不見了：{missing}"
        for v in vs:
            seed, kind = VARS[v]
            j = {"id": f"{ep}_{sid}_{v}", "kind": kind, "card": "any", "seed": seed, "image_paths": refs,
                 "prompt": prompt, "width": 1280, "height": 720, "retouch": m1.RETOUCH,
                 "note": "11-18 09:4x john 審 V13：店內格局對照實景照重拍"}
            put(j, f"22{k:02d}{v}_{j['id']}.json", dry)
            n += 1
    for v, seed in (("t1", 55), ("t2", 66)):
        j = {"id": f"mt03_s02_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": [TRAY_SRC],
             "prompt": TRAY_PROMPT, "width": 1280, "height": 720, "note": "11-18 托盤清空，耳內式之後合成"}
        put(j, f"230{v}_{j['id']}.json", dry)
        n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
