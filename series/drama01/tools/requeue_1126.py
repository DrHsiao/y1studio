"""11-26 重看 43 鏡（john「新的分鏡和配音再看一次」）發現 1 鏡劇情不對：
mt04 s06 回憶「每次保養都帶蛋餅來的老客人」＝許安（27 歲，mt03 蛋餅與濾網），但定稿畫成粗糙、有斑點的中老年手臂。
→ 只改手：換成年輕女生纖細、皮膚乾淨的手和前臂（袖口是許安的白色短袖 T 恤），紙袋、櫃檯、背景都不動。
e／f＝Qwen-Image-Edit（種子 55／66）、k＝FLUX.3 klein edit，今晚夜班跑，明早挑。
用法：python3 requeue_1126.py [--dry]"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
from requeue_1118c import VARS, put  # noqa: E402
from requeue_1118f import KEEP  # noqa: E402

SRC = "/mnt/hdd/studio/series/drama01/picks/mt04/s06.png"
WHAT = ("the rough, freckled, middle-aged hand and forearm reaching in from the right become the slim, smooth hand and forearm "
        "of a young woman in her late twenties: light warm skin with no spots, no freckles and no wrinkles, short clean natural nails, "
        "no rings, no watch, the edge of a plain white short T-shirt sleeve at the top right. Same pose, gently setting down the same "
        "folded brown kraft paper bag at the same place on the white counter. Exactly one hand. The bag, counter, background, "
        "lighting and framing stay exactly the same.")


def main():
    dry = "--dry" in sys.argv
    assert os.path.exists(SRC)
    for v in "efk":
        seed, kind = VARS[v]
        j = {"id": f"mt04_s06_h{v}", "kind": kind, "card": "any", "seed": seed, "image_paths": [SRC],
             "prompt": KEEP + WHAT + m1.NOTEXT, "width": 1280, "height": 720,
             "note": "11-26 帶蛋餅的手改成許安（年輕女生）的手，其他不動"}
        put(j, f"960{v}_{j['id']}.json", dry)
    print("排好 3 件" if not dry else "（試跑）")


if __name__ == "__main__":
    main()
