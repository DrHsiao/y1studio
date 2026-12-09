"""11-18 早上第二輪：06:33 重拍的 c、d 裡還有 4 鏡不行 → 改提示詞（選定版當場景參考圖），版本代號 e、f（種子 55、66）今晚重拍。
用法：python3 requeue_1118b.py [--dry]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
from requeue_1118 import shot  # noqa: E402

REDO = [("mt02", "s05"), ("mt03", "s03"), ("mt03", "s05"), ("mt03", "s07")]


def main():
    dry = "--dry" in sys.argv
    n = 0
    for k, (ep, sid) in enumerate(REDO):
        refs, prompt = shot(ep, sid)
        missing = [p for p in refs if not os.path.exists(p)]
        assert not missing, f"{ep}_{sid} 參考圖不見了：{missing}"
        for v, seed in (("e", 55), ("f", 66)):
            j = {"id": f"{ep}_{sid}_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": refs,
                 "prompt": prompt, "width": 1280, "height": 720, "retouch": m1.RETOUCH,
                 "note": "11-18 第二輪重拍（早上 c、d 還不行）"}
            if dry:
                print(j["id"], [os.path.basename(p) for p in refs], len(prompt), prompt[-200:])
            else:
                f = f"{m1.Q}/21{k}{v}_{j['id']}.json"
                json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
                os.rename(f + ".edit", f)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
