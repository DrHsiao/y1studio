"""參考圖 v3c（11-16 07:0x john：「眼鏡行用真實店名中天眼鏡」）：v3 街景裡有眼鏡行的 5 張，招牌字改「中天眼鏡」重排。
提示詞直接取 v3 已跑完的 meta.json，只換招牌描述。"""
import json
O = "/mnt/hdd/studio/output/20261116"
Q = "/mnt/hdd/studio/queue"
for i, k in enumerate(["r3_st_row_day", "r3_st_row_night", "r3_st_corner", "r3_st_front", "r3_st_front_night"]):
    m = json.load(open(f"{O}/{k}/meta.json")); j = m.get("job", m)
    p = j["prompt"]
    p2 = (p.replace("a plain blue sign with the white Chinese characters 「眼鏡」",
                    "its real blue sign kept exactly as in Picture 1: a round blue-and-white logo on the left and the white "
                    "Chinese characters 「中天眼鏡」")
           .replace("the optical shop dark with its shutter down", "the optical shop 「中天眼鏡」 dark with its shutter down"))
    assert p2 != p, k
    jid = k.replace("r3_", "r3c_")
    job = {"id": jid, "kind": "edit", "card": "any", "seed": j.get("seed", 11), "width": j.get("width", 1280),
           "height": j.get("height", 720), "image_paths": j["image_paths"], "prompt": p2,
           "_purpose": "drama01 街景參考圖 v3c（11-16 john：眼鏡行用真實店名中天眼鏡）"}
    f = f"{Q}/{430 + i}_{jid}.json"
    json.dump(job, open(f, "w"), ensure_ascii=False, indent=1); print(f)
