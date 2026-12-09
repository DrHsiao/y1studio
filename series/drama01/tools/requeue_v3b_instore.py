"""11-16 john 定店長 v3b → 只重拍「店內有店長」的鏡頭（不用等街景）。
清單＝審片頁 affected.json 裡標「店長」的 25 鏡；門外／巷子 8 鏡＋動態 mt02 s01、mt03 s10 等 john 的街景截圖再排。
提示詞、參考圖、種子都沿用 queue_mt01／queue_mt02_04（MGR 已改 35 歲、canon 已換 v3b），同 id 重拍，
collect_mini_boards 會取最後一次成功的那張。
用法：python3 requeue_v3b_instore.py [--dry]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
import queue_mt02_04 as m24  # noqa: E402

INSTORE = {
    "mt01": ["s04", "s05", "s06", "s08", "s10", "s11"],
    "mt02": ["s03", "s05", "s06", "s07", "s08", "s10"],
    "mt03": ["s02", "s03", "s04", "s05", "s06", "s07", "s08"],
    "mt04": ["s01", "s02", "s03", "s05", "s07", "s09"],
}
BASE = 700


def main():
    dry = "--dry" in sys.argv
    eps = {"mt01": m1.SHOTS, **m24.EPS}
    jobs = []
    for ep, want in INSTORE.items():
        shots = {sid: (refs, prompt) for sid, refs, prompt in eps[ep]}
        for sid in want:
            refs, prompt = shots[sid]
            for v, seed in (("a", 11), ("b", 22)):
                jobs.append({"id": f"{ep}_{sid}_{v}", "kind": "edit", "card": "any", "seed": seed,
                             "image_paths": refs, "prompt": prompt + m1.STYLE, "width": 1280, "height": 720,
                             "note": "11-16 店長 v3b 重拍"})
    for k, j in enumerate(jobs):
        missing = [p for p in j["image_paths"] if not os.path.exists(p)]
        assert not missing, f"{j['id']} 參考圖不見了：{missing}"
        assert "old_" not in "".join(j["image_paths"]), j["id"]
        if not dry:
            json.dump(j, open(f"{m1.Q}/{BASE + k}_{j['id']}.json", "w"), ensure_ascii=False, indent=1)
    n_mgr = sum(1 for j in jobs if any("/manager/" in p for p in j["image_paths"]))
    print(f"{'（試算）' if dry else ''}排進佇列 {len(jobs)} 件（{len(jobs) // 2} 鏡 × a/b）；帶店長參考圖 {n_mgr} 件")


if __name__ == "__main__":
    main()
