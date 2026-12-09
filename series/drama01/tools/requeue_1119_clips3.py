"""11-19 15:0x 審片頁發現 3 個「動態」鏡頭從來沒做過影片（mt03 s03 保養、s06 比謝謝、mt04 s10 提垃圾出門）→ 排今晚夜班。
定稿劇照（picks/）放進 ComfyUI input；提示詞照今天下午的教訓：只寫正面、動作越少越穩（手、細小物件、人進出畫面最容易壞）。
同時用 kenburns_1119.py 先做慢推鏡備案。用法：python3 requeue_1119_clips3.py [--dry]"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402

INP = "/mnt/hdd/studio/input"
PK = "/mnt/hdd/studio/series/drama01/picks"
PROMPTS = {
    ("mt03", "s03"): "Wide shot of a quiet hearing-aid shop with a red wall. The woman in the white lab coat stands alone behind the white "
                     "counter, calmly and slowly tidying small items into a small white box and gently closing its lid, then resting her "
                     "hands on the counter. Nobody else in the shop the whole time. Locked, steady camera, soft warm light, realistic.",
    ("mt03", "s06"): "Close two-shot: the woman in the white lab coat holds her hands together in front of her chest and laughs shyly, "
                     "while the young woman in the navy apron beside her laughs out loud; both shoulders shake gently with laughter. "
                     "Both stay in the same place the whole time, faces fully visible. Very slow, steady camera push-in. Realistic, "
                     "natural motion, smooth soft skin, soft warm light.",
    ("mt04", "s10"): "Night street on a main road: the woman in the white lab coat hurries out of the brightly lit shop doorway carrying a "
                     "white garbage bag in each hand, walking quickly toward the camera along the arcade; the shop sign above stays "
                     "unchanged. Camera slowly backs away in front of her, following. Realistic, natural walking motion, warm street light.",
}


def main():
    dry = "--dry" in sys.argv
    for k, ((ep, sid), p) in enumerate(PROMPTS.items()):
        name = f"drama_pick_{ep}_{sid}_1119.png"
        if not dry and not os.path.exists(f"{INP}/{name}"):
            shutil.copy2(f"{PK}/{ep}/{sid}.png", f"{INP}/{name}")
        j = {"id": f"{ep}_{sid}_clip", "kind": "i2v", "card": "5717", "image": name, "seed": 1919,
             "prompt": "Cinematic live-action film shot, photorealistic. " + p,
             "width": 1280, "height": 720, "length": 81, "note": "11-19 動態補做（定稿劇照）"}
        f = f"{m1.Q}/932{k}_{j['id']}.json"
        if dry:
            print(os.path.basename(f), j["prompt"][:100])
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {len(PROMPTS)} 段")


if __name__ == "__main__":
    main()
