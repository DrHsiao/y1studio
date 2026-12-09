"""11-18 13:2x john：「02應該在大馬路上，不是小巷子裡」→ mt01 s02 改大馬路人行道（queue_mt01 SHOTS s02），
今晚重拍 Qwen 兩版（e／f）＋FLUX.3 klein 一版（k）。用法：python3 requeue_1118e.py [--dry]"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
from requeue_1118 import shot  # noqa: E402
from requeue_1118c import VARS, put  # noqa: E402


def main():
    dry = "--dry" in sys.argv
    refs, prompt = shot("mt01", "s02")
    assert all(os.path.exists(p) for p in refs), refs
    for v in "efk":
        seed, kind = VARS[v]
        j = {"id": f"mt01_s02_{v}", "kind": kind, "card": "any", "seed": seed, "image_paths": refs, "prompt": prompt,
             "width": 1280, "height": 720, "retouch": m1.RETOUCH, "note": "11-18 john：02 應該在大馬路上，不是小巷子"}
        put(j, f"232{v}_{j['id']}.json", dry)
    print(f"{'（試算）' if dry else ''}排進佇列 3 件")


if __name__ == "__main__":
    main()
