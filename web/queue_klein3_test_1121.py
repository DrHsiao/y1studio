"""11-21 john 問要不要換更高等級的模型 → H3-Image 授權要求公開圖標示 AI（跟官網不放 AI 聲明衝突），
改測本機已有的 FLUX.3 Image Klein（AA 修圖榜 1068 > FLUX.2 [dev] 1000；授權只在法律要求時標 AI）。
拿 web6／promo3 最難的 6 個鏡頭，提示詞、參考圖、種子跟 FLUX.2 版完全相同，只換模型，方便並排比。
不修膚（不設 retouch）。weight 35：排在 promo3 a 版（40）之後、b 版（30）之前。
用法：python3 queue_klein3_test_1121.py [--dry]"""
import glob
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
O = "/mnt/hdd/studio/output"
SRC = {  # 鏡頭 → 拿哪一件 FLUX.2 工作的提示詞與參考圖
    "x12": "web5_x12_f2d_c",
    "x07": "web6_x07_f2d_a",
    "i02": "web6_i02_f2d_a",
    "p04": "promo3_p04_f2d_a",
    "w01": "web6_w01_f2d_a",
    "x05": "web6_x05_f2d_e",
}


def src_job(jid):
    hit = glob.glob(f"{O}/2026112*/{jid}/meta.json") or glob.glob(f"{Q}/*_{jid}.json*")
    assert hit, jid
    return json.load(open(hit[0]))


def main():
    dry = "--dry" in sys.argv
    n = 0
    for gi, (key, jid) in enumerate(SRC.items()):
        m = src_job(jid)
        for ab, seed in (("a", int(m["seed"])), ("b", int(m["seed"]) + 2000)):
            j = {"id": f"k3t_{key}_{ab}", "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 35,
                 "image_paths": m["image_paths"], "prompt": m["prompt"], "width": 1600, "height": 896,
                 "note": f"11-21 FLUX.3 klein 測試：跟 {jid} 同提示詞／參考圖，只換模型"}
            f = f"{Q}/973{gi:02d}{ab}k_{j['id']}.json"
            n += 1
            if dry:
                print(os.path.basename(f), seed, len(m["image_paths"]), len(m["prompt"]))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
