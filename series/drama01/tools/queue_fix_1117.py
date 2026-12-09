"""11-17 john 審 mt01：「03 的 a 家中不應該有紅色商標、b 店長角色錯誤；04 店長太老（老人斑、皺紋都不該有，35 歲美女）；
10 有大問題；11 跟 04 一樣；每個人都有縐紋和老人斑；助聽器都很奇怪（用商品資料的照片）」。

第一段（ref_*）：修定稿參考圖——秀英全身去背（原圖背景是她家縫紉機房間）、許安的助聽器照商品照重畫、店長 v3b 年輕化
（參考 john 給的本人照片 mgr_ref3_34smile）。
第二段（試拍）：新畫風（拿掉底片顆粒／銳利、皮膚寫進正面提示詞）＋改好的參考圖，用「@ref_*」接第一段的輸出
（studio_night.py 11-17 起支援：等那件做好才開工）。店長兩版對照：a＝原 v3b、b＝年輕化（s04、s11）。
用法：python3 queue_fix_1117.py [--dry]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
import queue_mt02_04 as m24  # noqa: E402

R = m1.R
SRC_MGR = f"{R}/manager/src/mgr_ref3_34smile.jpg"
KEEP = " Keep her identity, framing, pose, clothes and background exactly the same."
YOUNG = (" Make her look like a beautiful, bright and energetic 35-year-old, the same lively and youthful look as the "
         "woman in picture 2: smooth fair skin with no wrinkles, no spots and no eye bags, light natural makeup, a "
         "natural warm smile. Keep her short black hair just below the jawline with side-swept bangs tucked behind "
         "her ears, the white lab coat, the navy top, the background and the framing exactly the same.")
HA = (" Picture 2 is a product photo of a small beige receiver-in-canal hearing aid. Replace the device on her ear with "
      "this hearing aid worn correctly: the small beige body tucked behind the ear, a thin clear wire running over the "
      "top of the ear into the ear canal. Remove any earphone cable hanging down. Smooth clear skin.")
REFS = [
    ("ref_xy_plain", [m1.XY_FULL],
     "Keep this elderly woman exactly the same: same face, short gray hair, beige knitted cardigan, small floral blouse, "
     "trousers, shoes and standing pose. Remove the basket; her hands hang relaxed at her sides. Replace the whole "
     "background (room, sewing machine, furniture, window, door) with a plain seamless light gray studio backdrop and "
     "floor, soft even studio light. Kind well-kept face with soft skin, no age spots."),
    ("ref_an34_ha", [m24.AN_34, m1.HA_RIC], "Picture 1 is a portrait of a young woman." + HA + KEEP),
    ("ref_anfront_ha", [m24.AN_FRONT, m1.HA_RIC], "Picture 1 is a portrait of a young woman." + HA + KEEP),
    ("ref_mgr_front_y", [m1.MGR_FRONT, SRC_MGR], "Picture 1 is a portrait of a woman in a white lab coat." + YOUNG),
    ("ref_mgr_34l_y", [m1.MGR_PROFILE, SRC_MGR], "Picture 1 is a portrait of a woman in a white lab coat." + YOUNG),
    ("ref_mgr_34r_y", [m1.MGR_34R, SRC_MGR], "Picture 1 is a portrait of a woman in a white lab coat." + YOUNG),
]
SUB = {m1.XY_PLAIN: "@ref_xy_plain", m24.AN_34: "@ref_an34_ha", m24.AN_FRONT: "@ref_anfront_ha",
       m1.MGR_FRONT: "@ref_mgr_front_y", m1.MGR_PROFILE: "@ref_mgr_34l_y", m1.MGR_34R: "@ref_mgr_34r_y"}
# (集, 鏡, 哪幾版用年輕化店長)；s04、s11 的 a 版留原 v3b 當對照
TESTS = [("mt01", "s03", "ab"), ("mt01", "s04", "b"), ("mt01", "s05", "ab"), ("mt01", "s10", "ab"),
         ("mt01", "s11", "b"), ("mt02", "s06", "ab"), ("mt03", "s01", "ab")]
BASE = 900


def main():
    dry = "--dry" in sys.argv
    eps = {"mt01": m1.SHOTS, **m24.EPS}
    jobs = [{"id": i, "kind": "edit", "card": "any", "seed": 11, "image_paths": refs, "prompt": p,
             "note": "11-17 定稿參考圖修正"} for i, refs, p in REFS]
    for ep, sid, young in TESTS:
        refs, prompt = next((r, p) for s, r, p in eps[ep] if s == sid)
        for v, seed in (("a", 11), ("b", 22)):
            rr = [SUB.get(r, r) if (v in young or not r.startswith(f"{R}/manager/")) else r for r in refs]
            jobs.append({"id": f"{ep}_{sid}_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": rr,
                         "prompt": prompt + m1.style_for(refs), "width": 1280, "height": 720,
                         "note": "11-17 新畫風試拍" + ("（年輕化店長）" if v in young else "（原 v3b 店長）")})
    for k, j in enumerate(jobs):
        missing = [p for p in j["image_paths"] if not p.startswith("@") and not os.path.exists(p)]
        assert not missing, f"{j['id']} 參考圖不見了：{missing}"
        if dry:
            print(j["id"], [os.path.basename(p) for p in j["image_paths"]])
        else:
            json.dump(j, open(f"{m1.Q}/{BASE + k}_{j['id']}.json", "w"), ensure_ascii=False, indent=1)
    print(f"{'（試算）' if dry else ''}排進佇列 {len(jobs)} 件：參考圖 {len(REFS)}、試拍 {len(jobs) - len(REFS)}")


if __name__ == "__main__":
    main()
