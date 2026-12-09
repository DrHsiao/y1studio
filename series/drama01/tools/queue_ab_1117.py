"""11-17 john：「耳機仍然不自然，再想其他辦法或升級圖片、影片生成模型」「LTX-2.3 也一起下載測試」→ 模型 A/B。
同一鏡、同參考圖、同提示詞，比：
  現用  edit（Qwen-Image-Edit-2511＋Lightning 8 步）＝今晚佇列裡的 mt01_* 本來就有
  edit_full   Qwen-Image-Edit-2511 不加速（20 步、cfg 4、負面提示有效）
  edit_klein  FLUX.2 klein 4B（Apache 2.0）
  i2v_ltx     LTX-2.3 22B distilled（對照今晚 Wan 2.2 的 mt01_s09_clip、mt02_s01_clip）
另加一題「助聽器」：許安（不戴版）＋商品照，看新模型能不能自然戴上。
這些種類只有 11-17 之後的 studio_night.py 認得：今晚 20:44 開工的舊程式不會撿，做完佇列收工後，
下一個整點檢查（04:30／05:00…）會用新程式再開工做這批。
用法：python3 queue_ab_1117.py [--dry]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
import queue_mt02_04 as m24  # noqa: E402

NEG = ("age spots, wrinkles, freckles, blemishes, eye bags, old looking skin, extra person, duplicate person, extra arms, "
       "extra hands, extra fingers, deformed face, text, watermark, logo, cartoon, blurry")
HA_PROMPT = ("Picture 1 shows a young woman. Picture 2 is a small beige behind-the-ear hearing aid. She wears this hearing aid "
             "on her left ear exactly the way real users wear it: the small beige body sits hidden behind the top of her ear, "
             "only a thin sliver of it visible behind the ear; nothing in front of the ear, no wire or cable visible, no earbud. "
             "Keep her face, hair, clothes, pose, framing and background exactly the same.")
BASE = 950


def shot(sid):
    refs, prompt = next((r, p) for s, r, p in m1.SHOTS if s == sid)
    return refs, prompt + m1.counter_for(refs) + m1.style_for(refs)


def main():
    dry = "--dry" in sys.argv
    jobs = []
    for sid in ("s11", "s03", "s05"):
        refs, prompt = shot(sid)
        jobs.append({"id": f"ab_full_mt01_{sid}", "kind": "edit_full", "card": "any", "seed": 11, "image_paths": refs,
                     "prompt": prompt, "negative": NEG, "steps": 20, "cfg": 4.0, "width": 1280, "height": 720,
                     "retouch": m1.RETOUCH})
        for seed in (11, 22):
            jobs.append({"id": f"ab_klein_mt01_{sid}_{seed}", "kind": "edit_klein", "card": "any", "seed": seed,
                         "image_paths": refs, "prompt": prompt, "width": 1280, "height": 720, "retouch": m1.RETOUCH})
    ha_refs = [m24.AN_34, f"{m1.R}/products/ha_ric_beige.png"]
    jobs.append({"id": "ab_full_ha", "kind": "edit_full", "card": "any", "seed": 11, "image_paths": ha_refs,
                 "prompt": HA_PROMPT, "negative": "earphone, earbud, cable, wire, hook, headphones, " + NEG,
                 "steps": 20, "cfg": 4.0})
    for seed in (11, 22):
        jobs.append({"id": f"ab_klein_ha_{seed}", "kind": "edit_klein", "card": "any", "seed": seed, "image_paths": ha_refs,
                     "prompt": HA_PROMPT, "width": 864, "height": 1152})
    clips = {("mt01", "s09"): next(p for s, p in m1.CLIPS if s == "s09"),
             ("mt02", "s01"): next(p for e, s, p in m24.CLIPS if (e, s) == ("mt02", "s01"))}
    for (ep, sid), p in clips.items():
        jobs.append({"id": f"ab_ltx_{ep}_{sid}", "kind": "i2v_ltx", "card": "5717", "image_from": f"{ep}_{sid}_a",
                     "seed": 2202, "prompt": "Cinematic live-action film shot, photorealistic. " + p,
                     "width": 1280, "height": 720, "length": 121, "fps": 24})
    for k, j in enumerate(jobs):
        missing = [p for p in j.get("image_paths", []) if not os.path.exists(p)]
        assert not missing, f"{j['id']} 參考圖不見了：{missing}"
        j["note"] = "11-17 模型 A/B（john：升級圖片、影片模型；LTX-2.3 也測）"
        if dry:
            print(j["id"], j["kind"], [os.path.basename(p) for p in j.get("image_paths", [])] or j.get("image_from"))
        else:
            json.dump(j, open(f"{m1.Q}/{BASE + k}_{j['id']}.json", "w"), ensure_ascii=False, indent=1)
    print(f"{'（試算）' if dry else ''}排進佇列 {len(jobs)} 件")


if __name__ == "__main__":
    main()
