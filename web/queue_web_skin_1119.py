"""11-19 17:0x john：「首頁那張照片的臉上光澤怪怪的」→ 後製（skinfix.py）他說「現在更怪」已撤回。
真正原因在生成：提示詞寫「smooth, even, clear skin」＋Lightning 8 步＋修膚 0.85 → 臉像塑膠、鼻樑硬色階。
今晚夜班先拿首頁 4 張店長照試：提示詞改「真實膚質、細毛孔、霧面不油亮」、修膚降到 0.35；每張快速版兩個種子，w01、w04 加一版完整模式（20 步）。
17:1x john：「找一下原照，然後再製一次好了」→ 臉的參考圖改用店長本人原照 src/mgr_ref3_34smile.jpg（真實膚質；
canon/ch_mgr_*.png 是 AI 修過的、本身就像塑膠，網站照片全部跟著平）。原照只當生成參考，不上網站。
明早 1:1＋網站尺寸都比過、做預覽給 john 看，**他點頭才換上線**。用法：python3 queue_web_skin_1119.py [--dry]"""
import glob
import json
import os
import re
import sys

Q = "/mnt/hdd/studio/queue"
O = "/mnt/hdd/studio/output"
# 17:1x john：「幾乎每一張店長照都有這問題，臉上反光都變成一整塊」→ 官網上有店長的 15 張全部重拍（finish_web.py 目前用的那一版）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finish_web as fw  # noqa: E402
MGR = ["w01", "w02", "w03", "w04", "w05", "w06", "w07", "i02", "i03", "x01", "x04", "x05", "x07", "x12", "x16"]
SRC = {k: glob.glob(f"{O}/2026111[89]/{fw.PICKS[k][0]}/meta.json")[0][len(O) + 1:-len("/meta.json")] for k in MGR}
FULL = {"w01", "w04"}
SKIN = ("Everyone looks fresh and healthy, with natural, realistic skin: real skin texture with fine pores, a soft matte finish "
        "with no oily shine and no plastic or airbrushed look, gentle natural shading on the nose and cheeks, soft flattering light "
        "on the faces: no age spots, no freckles, no blemishes, no deep wrinkles, no eye bags.")
REAL = "/home/john/studio/series/drama01/assets/refs/manager/src/mgr_ref3_34smile.jpg"
FACE = ("Picture 1 is a real casual snapshot of the woman: keep her face, features and real natural skin texture exactly as in "
        "Picture 1 (she is a bright, energetic Taiwanese woman who looks about 35, light natural makeup, lively eyes). In the new photo "
        "her short black hair is neatly styled just below the jawline with side-swept bangs tucked behind her ears, and she wears a "
        "crisp white doctor's lab coat with no name tag; ignore her casual clothes, the bag strap and the street background of Picture 1.")
KEEP = ("id", "kind", "card", "seed", "image_paths", "prompt", "width", "height", "retouch", "note")


def main():
    dry = "--dry" in sys.argv
    n = 0
    for k, (key, path) in enumerate(SRC.items()):
        m = json.load(open(f"{O}/{path}/meta.json"))
        base = {x: m[x] for x in KEEP if x in m}
        p, c = re.subn(r"Everyone looks fresh and healthy, with smooth, even, clear skin.*?no eye bags\.", SKIN, base["prompt"])
        p, c2 = re.subn(r"Picture 1 shows the woman in the white doctor's lab coat \(.*?\)\.", FACE, p)
        assert c == 1 and c2 == 1, key
        base["image_paths"] = [REAL] + base["image_paths"][1:]      # 臉：店長原照；場景：店內實景照（照舊）
        vers = [(m["kind"], s, "s" + str(i + 1)) for i, s in enumerate((303, 404))]
        if key in FULL:
            vers.append(("edit_full", 303, "full"))
        for kind, seed, tag in vers:
            j = dict(base, id=f"web3_{key}_{tag}", kind=kind, seed=seed, prompt=p, retouch=0.35,
                     note="11-19 john：店長照臉上反光變一整塊 →「找一下原照再製一次」：店長原照當臉部參考＋真實膚質提示詞＋修膚 0.35（官網 15 張）")
            f = f"{Q}/95{k:02d}{tag[-1]}_{j['id']}.json"
            n += 1
            if dry:
                print(os.path.basename(f), kind, seed)
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
