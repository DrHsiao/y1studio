"""11-23 11:0x john：衛教影片開頭動態「要用台灣人或直接用店長和短劇角色或模特」（Pexels 外國人停用）＋「開頭必須要有標題字幕」。
→ 用官網 H3 第 5 輪的照片（店長、m01、長輩和家人；已上線、看過手和臉）做 Wan 2.2 I2V 動態開頭片段（1280×720、65 格≈4 秒、16fps）。
片段做好由我挑過放 /mnt/hdd/studio/stock_video/own/<id>.mp4，openers.json 標題材關鍵字；render_slides 疊標題後當開頭 3 秒。
耳機題材等今晚 m01 橫式照（m01s_wide_a）好了接著做（image_from）。weight 40。用法：python3 queue_openers_1123.py [--dry]"""
import glob, json, os, shutil, sys
import cv2

Q = "/mnt/hdd/studio/queue"
INP = "/mnt/hdd/studio/input"
P = "/mnt/hdd/studio/web/picks_h3v5"
CAM = ("Realistic live-action video, natural true-to-life colors, gentle slow camera push-in, steady framing, faces stay natural and "
       "consistent, natural blinking, no text appears. ")
CLIPS = {
    "family": ("p02", "A grandfather and his young granddaughter look at a phone together on the sofa and laugh happily; the granddaughter "
                      "leans on his shoulder and he chuckles warmly."),
    "chat": ("x13", "An elderly man and his daughter sit on a park bench under autumn trees chatting; he smiles and nods while she laughs, "
                    "leaves sway softly in the breeze."),
    "care": ("x10", "A grandfather gently wipes a small hearing aid with a soft cloth while his grandson watches and smiles."),
    "test": ("x04", "Inside the sound booth the elderly man in headphones raises his hand with a small smile; on the other side of the glass "
                    "the woman in the white lab coat and his daughter watch him and smile encouragingly."),
    "fit": ("x07", "The woman in the white lab coat holds up a small mirror; the elderly man turns his head slightly to look at his ear in "
                   "the mirror and smiles; his daughter behind him smiles with her hands on his shoulders."),
    "call": ("x14", "A grandmother and her granddaughter wave happily at a tablet during a video call, smiling and laughing."),
    "visit": ("i02", "On a home visit, the woman in the white lab coat shows a small open charging case to the grandmother, who looks at it "
                     "and smiles warmly; the little granddaughter smiles beside her."),
}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, (k, (src, act)) in enumerate(CLIPS.items()):
        jid = f"op_{k}"
        f = f"{Q}/995{i:02d}v_{jid}.json"
        if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
            continue
        name = f"{jid}_start.png"
        if not dry:
            im = cv2.imread(f"{P}/{src}.png")
            cv2.imwrite(f"{INP}/{name}", cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA))
        j = {"id": jid, "kind": "i2v", "card": "5717", "image": name, "seed": 1123 + i, "prompt": CAM + act,
             "width": 1280, "height": 720, "length": 65, "weight": 40, "note": f"11-23 衛教影片開頭動態（{src}，自己的角色）"}
        n += 1
        if dry:
            print(os.path.basename(f), src)
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    # 耳機：等 m01 橫式照
    jid = "op_earphones"
    if not glob.glob(f"{Q}/*_{jid}.json*") and not glob.glob(f"{Q}/done/*_{jid}.json*"):
        j = {"id": jid, "kind": "i2v", "card": "5717", "image_from": "m01s_wide_a", "seed": 1199,
             "prompt": CAM + "The young woman listens to music with white wired earphones under green trees, smiling softly, her hair moving "
                             "slightly in the breeze, leaves swaying in the soft bokeh background.",
             "width": 1280, "height": 720, "length": 65, "weight": 39, "note": "11-23 衛教影片開頭動態（m01 耳機）"}
        n += 1
        if not dry:
            json.dump(j, open(f"{Q}/99599v_{jid}.json.edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f"{Q}/99599v_{jid}.json.edit", f"{Q}/99599v_{jid}.json")
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
