"""11-28 john：「有什麼影片拍攝工作要做可以用今天空閒來做」→ 選「兩件都做」（今晚 19:00～週一 07:55 顯卡空檔，主力用水冷卡 5717）：
① 衛教影片的 H3 素材換 FLUX.3（11-24 john 改用 FLUX.3、H3 封存留下的待辦）：
   - 店長：大綱頁的櫃檯照（mgr_counter）、開口說話的底圖（給之後的 S2V）。照 11-24 規則：臉朝鏡頭、閉嘴微笑、臉 ≥250 像素；
     參考只用店長本人照＋門市櫃檯實景照（web/queue_klein3_web_1124.py 的 mgr()，皮膚霧面、無細紋斑點、白袍沒繡字）。3 個種子，換上線前給 john 看、放大找痣。
   - 家人生活照：x13、i04、x10 官網已有 FLUX.3 上線版（picks_k3w，john 看過）直接沿用；p02、x14、hp02、hp03 重拍。
     這幾頁只是講故事，**不畫助聽器**（FLUX.3 畫耳朵常錯：11-24 試了五種都不行）；只放一位長輩＋一位年輕家人。
     FLUX.3 至少要一張參考 → 用官網 FLUX.3 的 i04（家裡喝茶）當光線色調參考，不照抄人物（不拿 H3 產出當參考）。
② 開場短片：官網已上線的 FLUX.3 照片做 Wan 2.2 I2V（照 web/queue_openers_1123.py：1280×720、65 格≈4 秒、16fps），我挑過才放進 stock_video/own。
權重：照片 70、短片 40（5717 prefer heavy＝權重高的先做，照片先出來先挑）。
用法：/home/john/studio/venv/bin/python queue_flux3_assets_1128.py [--dry]"""
import glob
import json
import os
import sys

import cv2

sys.path.insert(0, "/home/john/studio/web")
from queue_klein3_web_1124 import CLEAN, ELDER, LIGHT, ONLY_MGR, Q, RECEPT, SLIDE, mgr, store  # noqa: E402

INP = "/mnt/hdd/studio/input"
K3W = "/mnt/hdd/studio/web/picks_k3w"
NOTE = "11-28 john「兩件都做」：衛教影片 H3 素材換 FLUX.3（候選，john 看過才換）"
SEEDS_MGR = {"a": 404, "b": 1717, "c": 3131}
SEEDS_HOME = {"a": 404, "b": 1717}
STYLE = (f"Picture 1 is a reference only for the photographic style, the soft natural window light and the warm true-to-life colors; "
         "do not copy its people, faces or composition. ")
NO_AID = ("Nobody in the picture wears earphones, earbuds or hearing aids; everyone's ears are natural and uncovered. "
          "The picture contains exactly one elderly person. ")
FACE = ("Her face is large and clear in the frame, about one quarter to one third of the picture height, turned directly toward the camera, "
        "lips gently closed in a warm, natural smile. ")
WALL = "The red wall behind her is a smooth, deeply blurred plain red surface with no sign or text. "


def shots():
    s = {}
    # ── 店長（3 個種子）──
    s["kmgr_counter"] = mgr(store(4, "reception area with a red feature wall behind a white angled counter")
                            + "A portrait from the waist up of the manager standing behind the white reception counter, facing the camera, "
                            "both hands resting lightly on the counter edge at the bottom of the frame. " + FACE
                            + "She stands in the right third of the frame; the left half is the softly blurred reception area with open "
                            "space. " + WALL + "She is the only person in the picture. ", [RECEPT], SLIDE)
    s["kmgr_greet"] = mgr(store(4, "reception area with a red feature wall behind a white angled counter")
                          + "A chest-up portrait of the manager standing in front of the reception counter, facing the camera directly, her "
                          "hands loosely clasped in front of her at waist level, as if about to greet the viewer. " + FACE
                          + "She stands slightly right of center; the left part of the frame is the softly blurred reception area with open "
                          "space. " + WALL + "She is the only person in the picture. ", [RECEPT], SLIDE)
    # ── 家人生活照（不畫助聽器）──
    ref = [f"{K3W}/i04.png"]
    home = lambda scene: (ref, STYLE + scene + NO_AID + ELDER + LIGHT + CLEAN, SLIDE)  # noqa: E731
    s["kf_p02"] = home("A warm photograph: an elderly Taiwanese man in his 70s with short gray hair and a gray cardigan and his granddaughter "
                       "of about 10 in a yellow sweater sit close together on a sofa in a bright living room, looking at a plain black phone "
                       "he holds and laughing together; its back is plain matte black with no logo. ")
    s["kf_x14"] = home("A warm photograph: an elderly Taiwanese woman in her 70s with short gray hair and a soft beige cardigan and her "
                       "granddaughter of about 12 sit side by side at a table at home, smiling and waving together during a video call on a "
                       "tablet propped on the table; the tablet's screen faces away from the camera and its back is completely plain. Potted "
                       "plants and soft window light. ")
    s["kf_hp02"] = home("A warm photograph: an elderly Taiwanese woman in her 70s with short gray hair and her grandson of about 16 sit at a "
                        "dining table at home; he leans toward her and patiently shows her how to read a message on a plain black phone, "
                        "and she smiles, nodding. The phone's back is plain matte black with no logo. ")
    s["kf_hp03"] = home("A warm photograph: an elderly Taiwanese man in his 70s with gray hair and a navy polo shirt and his son in his early "
                        "40s in a light blue shirt sit at a small wooden table by a window at home with a plate of steamed buns and two cups "
                        "of tea, chatting and laughing face to face. ")
    return s


CAM = ("Realistic live-action video, natural true-to-life colors, gentle slow camera push-in, steady framing, faces stay natural and "
       "consistent, natural blinking, no text appears. ")
CLIPS = {  # 開場短片：官網已上線的 FLUX.3 照片（picks_k3w）→ I2V
    "chat": ("x13", "An elderly man and his daughter sit on a park bench under autumn trees chatting; he smiles and nods while she "
                    "laughs, leaves sway softly in the breeze."),
    "tea": ("i04", "A three-generation family gathers around a wooden table at home with tea and orange slices; the grandfather laughs "
                   "warmly while the children smile and the parents chat."),
    "care": ("x10", "A grandson and his grandfather sit side by side at a table at home; the grandfather carefully tidies small items "
                    "into an open box with his fingertips while the grandson watches and smiles."),
    "test": ("x03", "Inside a quiet sound booth, an elderly man wearing gray test headphones raises both hands with a small, pleased "
                    "smile while his daughter beside him smiles encouragingly."),
    "visit": ("i03", "At the shop counter, the woman in the white lab coat smiles and hands a paper cup of warm water to an elderly man, "
                     "while his daughter beside him smiles."),
    "home": ("i02", "In a cozy living room, the woman in the white lab coat shows a small item in her open palm to a grandmother, who "
                    "looks at it and smiles warmly; the young granddaughter smiles beside her."),
}


def put(f, j, dry):
    if dry:
        print(os.path.basename(f), j["kind"], j.get("image") or len(j.get("image_paths", [])), j["weight"])
        return
    json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
    os.rename(f + ".edit", f)


def exists(jid):
    return bool(glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*")
                or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"))


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, (k, (imgs, prompt, (w, h))) in enumerate(shots().items()):
        assert len(imgs) <= 4, k
        for p in imgs:
            assert os.path.exists(p), p
        for ab, seed in (SEEDS_MGR if k.startswith("kmgr") else SEEDS_HOME).items():
            jid = f"{k}_{ab}"
            if exists(jid):
                continue
            put(f"{Q}/9960{i:02d}{ab}k_{jid}.json",
                {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 70, "image_paths": imgs,
                 "prompt": prompt, "width": w, "height": h, "note": NOTE}, dry)
            n += 1
    for i, (k, (src, act)) in enumerate(CLIPS.items()):
        jid = f"op2_{k}"
        if exists(jid):
            continue
        name = f"{jid}_start.png"
        if not dry:
            im = cv2.imread(f"{K3W}/{src}.png")
            cv2.imwrite(f"{INP}/{name}", cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA))
        put(f"{Q}/9961{i:02d}v_{jid}.json",
            {"id": jid, "kind": "i2v", "card": "5717", "image": name, "seed": 1128 + i, "prompt": CAM + act,
             "width": 1280, "height": 720, "length": 65, "weight": 40,
             "note": f"11-28 衛教影片開場短片（官網 FLUX.3 {src}，自己的角色）"}, dry)
        n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
