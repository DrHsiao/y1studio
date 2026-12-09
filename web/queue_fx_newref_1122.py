"""11-22 10:0x 店長細紋（john：「店長臉上仍有細紋」）FLUX.2 版的修法：換官網專用平滑參考圖（refs_mgr_1122，H3 修過皮膚）
＋皮膚正面描述＋淺笑（大笑會擠出魚尾紋和法令紋）。跟現在選用的版本同種子、同場景，只換參考圖和表情描述。
x05（h 版已乾淨）、i02（Qwen 版已乾淨）、x07（兩段式，另外處理）不排。weight 20（排在 H3 那批和 x08 之後）。
注意：參考圖是 H3 做的，john 若要官網完全不沾 H3，這批不能用。用法：python3 queue_fx_newref_1122.py [--v2] [--dry]
13:3x --v2（web8_*）：john「店長變了一個人」→ 第 1 版平滑參考圖把店長改年輕、改瘦（web7 沒跑就移到 queue/hold/web7_1122/）；
改用第 2 版 refs_mgr2_1122（只撫平眼下，長相照 canon）。x04 不再從隔音室小窗看進去（john：「像遺照」）→ x04o（隔音室門開著從側面看）、
x04d（不用隔音室，長輩坐在檢查桌旁）各 2 個種子。"""
import glob
import json
import os
import sys

from queue_h3_smooth_1121 import SKIN, smooth

Q = "/mnt/hdd/studio/queue"
C = "/home/john/studio/series/drama01/assets/refs/manager/canon"
MR = "/home/john/studio/web/refs_mgr_1122"
REF = {f"{C}/ch_mgr_front_a.png": f"{MR}/mgr_front_a.png", f"{C}/ch_mgr_34r.png": f"{MR}/mgr_34r.png", f"{C}/ch_mgr_34l.png": f"{MR}/mgr_34l.png"}
SRC = {"w01": "web6_w01_f2d_c", "w03": "web6_w03_f2d_a", "w05": "web5_w05_f2d_a", "x04": "web6_x04_f2d_b", "x12": "web5_x12_f2d_c",
       "x16": "web6_x16_f2d_a", "i03": "web6_i03_f2d_a", "p04": "promo3_p04_f2d_a", "p05": "promo3_p05_f2d_a"}
OLD_SMILE = "a gentle natural smile with relaxed eyes."
NEW_SMILE = ("a soft, gentle slight smile with relaxed, open eyes, so the skin around her eyes and mouth stays perfectly smooth; "
             "the smooth skin under her eyes is flat and taut.")


def meta(jid):
    return json.load(open(sorted(glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}/meta.json"))[-1]))


V2 = "--v2" in sys.argv
if V2:
    MR = "/home/john/studio/web/refs_mgr2_1122"
    REF = {f"{C}/ch_mgr_front_a.png": f"{MR}/mgr_front_a.png", f"{C}/ch_mgr_34r.png": f"{MR}/mgr_34r.png", f"{C}/ch_mgr_34l.png": f"{MR}/mgr_34l.png"}
X04_OLD = ("Picture 2 is the hearing test desk next to the sound booth window in her shop. She sits at this desk operating the hearing test "
           "machine, looking up at the camera with a reassuring smile; through the small booth window behind her, an elderly Taiwanese man in "
           "his 70s wearing headphones is softly visible. His daughter, a Taiwanese woman in her early 40s (shoulder-length dark hair, beige "
           "sweater), sits on a chair beside the desk watching the window with a hopeful smile.")
X04_NEW = {
    "x04o": ("Picture 2 is the hearing test room of her shop. The heavy sound booth door stands wide open beside her desk, and the camera looks "
             "in at an angle from the side: inside the booth an elderly Taiwanese man in his 70s (gray hair, light blue shirt) sits in profile "
             "on a chair wearing plain gray test headphones, raising one hand with a small smile because he just heard a tone. She sits at the "
             "desk in the foreground on the right, turned toward him, one hand on the plain test console, smiling warmly as she watches him. "
             "His daughter, a Taiwanese woman in her early 40s (shoulder-length dark hair, beige sweater), stands in the open doorway with a "
             "hand on the door frame, smiling. Everyone is in the same bright room, naturally lit."),
    "x04d": ("Picture 2 is the hearing test room of her shop. An elderly Taiwanese man in his 70s (gray hair, light blue shirt) sits at the end "
             "of the white test desk wearing plain gray test headphones, raising one hand with a pleased smile because he just heard a tone. "
             "She sits at the desk beside him on the right, one hand on a small plain test console, looking at him with a warm, encouraging "
             "smile. His daughter, a Taiwanese woman in her early 40s (shoulder-length dark hair, beige sweater), sits on his other side with "
             "one hand resting on his arm, smiling. The three of them sit close together in the bright test room, with the sound booth softly "
             "blurred in the background."),
}


def jobs():
    if V2:
        m = meta("web6_x04_f2d_b")
        base = smooth(m["prompt"], "x04").replace(OLD_SMILE, NEW_SMILE)
        assert X04_OLD in base
        for i, (k, scene) in enumerate(X04_NEW.items()):
            for ab, sd in (("a", 2066), ("b", 4066)):
                yield f"9792{i}{ab}f", {"id": f"web8_{k}_f2d_{ab}", "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 21,
                                        "image_paths": [REF.get(x, x) for x in m["image_paths"]], "prompt": base.replace(X04_OLD, scene),
                                        "width": 1600, "height": 900, "note": "11-22 x04 新構圖（john：小窗看進去像遺照）＋第 2 版參考圖"}
    for i, (k, jid) in enumerate(SRC.items()):
        if V2 and k == "x04":
            continue
        m = meta(jid)
        p = m["prompt"] if "looks about 32 years old" in m["prompt"] else smooth(m["prompt"], k)
        assert OLD_SMILE in p, k
        p = p.replace(OLD_SMILE, NEW_SMILE)
        if k in ("w05", "x12"):   # 這兩張舊提示詞的皮膚段落格式不同（smooth() 換不到）→ 確認沒有否定句細紋清單
            assert "crow" not in p, k
        imgs = [REF.get(x, x) for x in m["image_paths"]]
        assert any(x.startswith(MR) for x in imgs), k
        yield f"{'9791' if V2 else '9790'}{i}f", {"id": f"{'web8' if V2 else 'web7'}_{k}_f2d_a", "kind": "edit_flux2dev", "card": "5717", "seed": int(m["seed"]), "weight": 20,
                            "image_paths": imgs, "prompt": p, "width": 1600, "height": 900,
                            "note": f"11-22 店長細紋：{jid} 換平滑參考圖{'第 2 版' if V2 else ''}＋淺笑"}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for pre, j in jobs():
        f = f"{Q}/{pre}_{j['id']}.json"
        if glob.glob(f"{Q}/*_{j['id']}.json*") or glob.glob(f"{Q}/done/*_{j['id']}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{j['id']}"):
            continue
        n += 1
        if dry:
            print(os.path.basename(f), j["seed"], [os.path.basename(x) for x in j["image_paths"]])
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
