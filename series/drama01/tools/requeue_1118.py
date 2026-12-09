"""11-18 早上審今晚重拍：43 鏡裡 9 鏡兩版都不能用 → 改提示詞，用新版本代號 c、d（種子 33、44）重拍。
john 11-18：「不堪用的整理一下」「店裡只有店長一個員工」。用法：python3 requeue_1118.py [--dry]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
import queue_mt02_04 as m24  # noqa: E402

REDO = [("mt01", "s04"), ("mt01", "s08"), ("mt02", "s03"), ("mt02", "s04"), ("mt02", "s05"),
        ("mt03", "s03"), ("mt03", "s05"), ("mt03", "s07"), ("mt04", "s03")]


def shot(ep, sid):
    shots = [(s, r, p) for s, r, p in m1.SHOTS] if ep == "mt01" else m24.EPS[ep]
    refs, prompt = next((r, p) for s, r, p in shots if s == sid)
    return refs, prompt + m1.counter_for(refs) + m1.style_for(refs)


def main():
    dry = "--dry" in sys.argv
    n = 0
    for k, (ep, sid) in enumerate(REDO):
        refs, prompt = shot(ep, sid)
        missing = [p for p in refs if not os.path.exists(p)]
        assert not missing, f"{ep}_{sid} 參考圖不見了：{missing}"
        for v, seed in (("c", 33), ("d", 44)):
            j = {"id": f"{ep}_{sid}_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": refs,
                 "prompt": prompt, "width": 1280, "height": 720, "retouch": m1.RETOUCH,
                 "note": "11-18 重拍（今晚 a、b 都不能用）"}
            if dry:
                print(j["id"], [os.path.basename(p) for p in refs], prompt[-160:])
            else:
                f = f"{m1.Q}/2{k:02d}{v}_{j['id']}.json"
                json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
                os.rename(f + ".edit", f)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
