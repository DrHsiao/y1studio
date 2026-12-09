"""11-28 下午第二批（接 queue_flux3_assets_1128.py；下午 13:55～16:23 用 studio_extend 先做完第一批 20 件）：
① 店長開口說話（Wan 2.2 S2V）候選：FLUX.3 店長 a、c 兩組（kmgr_greet_a／c 用 web/compose_kmgr_1123.py 右移到 66%＝_cand_1128/greet_right_*.png），
   台詞和聲音照現在線上的（john 11-26 定 q1：_presenter/q1_greet2_16.wav「大家好，我是睿聲中正門市的驗配師」、q1_close2_16.wav「有什麼問題，都歡迎來門市找我們聊聊喔」），
   參數照 11-23 的 s2v_q1_greet2／close2。同一支影片裡大綱照和開口說話要是同一個人 → 兩個一起換，john 選 a 或 c。
② 家人照重拍：第一批拿官網 i04 當「風格參考」，FLUX.3 整張照抄 i04（人數、人物都不對）→ 這批**不給參考圖**（studio_night.py 11-28 起 edit_klein3 沒參考圖＝純文字生成）。
用法：/home/john/studio/venv/bin/python queue_flux3_assets_1128b.py [--dry]"""
import os
import sys

sys.path.insert(0, "/home/john/studio/knowledge")
sys.path.insert(0, "/home/john/studio/web")
from queue_flux3_assets_1128 import NO_AID, Q, SLIDE, exists, put  # noqa: E402
from queue_klein3_web_1124 import CLEAN, ELDER, LIGHT  # noqa: E402

P = "/mnt/hdd/studio/knowledge/_presenter"
C = "/mnt/hdd/studio/knowledge/_cand_1128"
REQ = ["/mnt/hdd/models/video/diffusion_models/wan2.2_s2v_14B_fp8_scaled.safetensors",
       "/mnt/hdd/models/video/audio_encoders/wav2vec2_large_english_fp16.safetensors"]
TALK = {
    "greet": ("q1_greet2_16.wav", 73, "introducing herself in a relaxed, friendly, conversational way"),
    "close": ("q1_close2_16.wav", 69, "warmly and casually inviting the viewer to visit the shop"),
}
NOTE = "11-28 john「兩件都做」：衛教影片店長 FLUX.3 候選（S2V 開場／結尾，john 選 a 或 c 才換）"
FAMILY = {
    "p02": "an elderly Taiwanese man in his 70s with short gray hair and a gray cardigan and his granddaughter of about 10 in a yellow "
           "sweater sit close together on a sofa in a bright living room, looking at a plain black phone he holds and laughing together; "
           "the phone's back is plain matte black with no logo. ",
    "x14": "an elderly Taiwanese woman in her 70s with short gray hair and a soft beige cardigan and her granddaughter of about 12 sit side "
           "by side at a table at home, smiling and waving together during a video call on a tablet propped on the table; the tablet's "
           "screen faces away from the camera and its back is completely plain. Potted plants and soft window light. ",
    "hp02": "an elderly Taiwanese woman in her 70s with short gray hair and her grandson of about 16 sit at a dining table at home; he "
            "leans toward her and patiently shows her how to read a message on a plain black phone, and she smiles, nodding. The phone's "
            "back is plain matte black with no logo. ",
    "hp03": "an elderly Taiwanese man in his 70s with gray hair and a navy polo shirt and his son in his early 40s in a light blue shirt "
            "sit at a small wooden table by a window at home with a plate of steamed buns and two cups of tea, chatting and laughing face "
            "to face. ",
}
PHOTO = ("A warm, realistic editorial photograph taken at home in Taipei with soft natural window light and warm true-to-life colors: ")
ONLY_TWO = "Only these two people are in the picture. "


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, s in enumerate("ac"):
        img = f"{C}/greet_right_{s}.png"
        assert os.path.exists(img), img
        for j, (k, (wav, length, how)) in enumerate(TALK.items()):
            jid = f"s2v_k3{s}_{k}"
            if exists(jid):
                continue
            assert os.path.exists(f"{P}/{wav}"), wav
            put(f"{Q}/99620{i}{j}s_{jid}.json",
                {"id": jid, "kind": "s2v", "card": "5717", "seed": 101, "weight": 67, "image_paths": [img],
                 "audio_path": f"{P}/{wav}",
                 "prompt": ("The woman in the white lab coat on the right side of the frame looks straight at the camera and talks "
                            f"naturally, {how}, with natural mouth movements that match her words, a warm smile, small natural head "
                            "movements and natural blinking. Her hands stay lightly clasped in front of her, the room behind her stays "
                            "still, soft natural light, realistic video."),
                 "width": 1280, "height": 720, "length": length, "requires": REQ, "note": NOTE}, dry)
            n += 1
    for i, (k, scene) in enumerate(FAMILY.items()):
        for ab, seed in {"a": 404, "b": 1717}.items():
            jid = f"kf2_{k}_{ab}"
            if exists(jid):
                continue
            put(f"{Q}/99621{i}{ab}k_{jid}.json",
                {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 70, "image_paths": [],
                 "prompt": PHOTO + scene + ONLY_TWO + NO_AID + ELDER + LIGHT + CLEAN, "width": SLIDE[0], "height": SLIDE[1],
                 "note": "11-28 家人照重拍：不給參考圖（第一批照抄了 i04）"}, dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
