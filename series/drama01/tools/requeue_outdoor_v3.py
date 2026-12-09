"""11-17 門外 8 鏡＋2 段動態重拍（john 街景截圖做的底圖 store/canon/st3_*；john：「今天夜班可以延長到工作全部完成」）。
提示詞、參考圖都在 queue_mt01／queue_mt02_04（11-17 已照實景改寫），這裡只挑門外的鏡頭重排；同 id 重拍，
collect_mini_boards 取最後一次成功的。動態用今天 a 版劇照接著拍（i2v 等劇照好了才開）。
用法：python3 requeue_outdoor_v3.py [--dry] [--ids 逗號分隔的 job id] [--base 起始編號]
11-17 10:2x：門口底圖第二版（真招牌、去門牌／馬賽克）後只重拍用到 st3_front_* 的：
  --ids mt01_s01_a,mt01_s01_b,mt01_s12_a,mt01_s12_b,mt02_s01_a,mt02_s01_clip --base 820"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
import queue_mt02_04 as m24  # noqa: E402

OUTSHOTS = {"mt01": ["s01", "s02", "s12"], "mt02": ["s01"], "mt03": ["s01", "s10"], "mt04": ["s10", "s11"]}
CLIPS = [("mt02", "s01"), ("mt03", "s10")]
BASE = 800


def main():
    dry = "--dry" in sys.argv
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    ids, base = arg("--ids", ""), int(arg("--base", BASE))
    ids = set(ids.split(",")) if ids else None
    eps = {"mt01": m1.SHOTS, **m24.EPS}
    jobs = []
    pick = OUTSHOTS if not ids else {ep: [sid for sid, _, _ in eps[ep]] for ep in eps}   # 給 --ids 時店內鏡也可以挑
    for ep, want in pick.items():
        shots = {sid: (refs, prompt) for sid, refs, prompt in eps[ep]}
        for sid in want:
            refs, prompt = shots[sid]
            for v, seed in (("a", 11), ("b", 22)):
                jobs.append({"id": f"{ep}_{sid}_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": refs,
                             "prompt": prompt + m1.style_for(refs), "width": 1280, "height": 720,
                             "note": "11-17 門外實景底圖重拍"})
    clip_txt = {(ep, sid): p for ep, sid, p in m24.CLIPS}
    for ep, sid in CLIPS:
        jobs.append({"id": f"{ep}_{sid}_clip", "kind": "i2v", "card": "5717", "image_from": f"{ep}_{sid}_a", "seed": 2202,
                     "prompt": "Cinematic live-action film shot, photorealistic. " + clip_txt[(ep, sid)],
                     "width": 1280, "height": 720, "length": 81, "note": "11-17 門外實景底圖重拍"})
    if ids:
        jobs = [j for j in jobs if j["id"] in ids]
        assert len(jobs) == len(ids), f"有 id 找不到：{ids - {j['id'] for j in jobs}}"
    for k, j in enumerate(jobs):
        missing = [p for p in j.get("image_paths", []) if not os.path.exists(p)]
        assert not missing, f"{j['id']} 參考圖不見了：{missing}"
        if not dry:
            json.dump(j, open(f"{m1.Q}/{base + k}_{j['id']}.json", "w"), ensure_ascii=False, indent=1)
    n = sum(1 for j in jobs if j["kind"] == "edit")
    print(f"{'（試算）' if dry else ''}排進佇列 {len(jobs)} 件：分鏡 {n} 張、動態 {len(jobs) - n} 段")


if __name__ == "__main__":
    main()
