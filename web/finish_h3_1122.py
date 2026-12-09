"""11-22 H3 第 3 輪（官方 PE 格式提示＋平滑參考圖 refs_mgr_1122）選用版 → 官網大小成品，只給 john 對照用，不上線。
H3 授權（AUP 12）：公開的圖要標示是機器生成 → 跟官網「不加 AI 說明」衝突，john 決定前不上線。
逐張 1:1 看臉、放大數手、看假字後的選版（12:5x）：
  w01 b、w03 b、w05 b、x07 b、x12 b（a 眼下／眼尾淡紋）；x04 a、x16 a、i03 a、p04 a（b 眼下淡紋或構圖切到人）；
  i02 兩版店長的手都去碰阿嬤的臉、x05 店長手上的助聽器和刷子黏在一起 → 不用，維持 FLUX 版。
輸出 /mnt/hdd/studio/web/picks_h3/{鏡頭}.png（2752 原尺寸）、{鏡頭}_2000.webp。框＝H3 原圖座標（2752×1536）。
用法：/home/john/studio/venv/bin/python finish_h3_1122.py [鏡頭 …]"""
import sys

argv = sys.argv[1:]
sys.argv = ["x"]
import preview_web6_1122 as pv  # noqa: E402

pv.OUT = "/mnt/hdd/studio/web/picks_h3"
PICKS = {
    "w01": ("h3or_w01_b", [], [], "店長形象照"),
    "w03": ("h3or_w03_b", [], [], "店長拿助聽器展示"),
    "w05": ("h3or_w05_b", [], [], "店長拿檢查耳機"),
    "x04": ("h3or_x04_a", [], [], "店長操作檢查儀"),
    "x07": ("h3or_x07_b", [], [], "店長幫長輩確認助聽器（耳內式）"),
    "x12": ("h3or_x12_b", [], [], "店長接電話"),
    "x16": ("h3or_x16_a", [], [(1290, 1300, 1960, 1440, 3.0, "paper")], "店長說明表單；表單假字糊掉"),
    "i03": ("h3or_i03_a", [], [], "櫃檯迎接長輩"),
    "p04": ("h3or_p04_a", [], [], "活動 4：店長在櫃檯教阿嬤設定"),
    "p05": ("h3or_p05_a", [], [], "活動 5：門市兌換（孫女陪）"),   # b 孫女被阿公擋住只剩手
}

# 14:0x 活動 H3 對照組（john：「把活動照片用H3造1組對照」）：r＝照 FLUX 構圖重畫（h3v4_*）、f＝H3 從頭構圖（h3v4f_*）
B2 = "/mnt/hdd/studio/web/bte2"
PROMO = {
    "p01r": (f"{B2}/p01_h3ite.png", [], [], "活動 1 H3 重畫版＋耳內式"),
    "p02r": (f"{B2}/p02_h3ite.png", [], [], "活動 2 H3 重畫版＋耳內式"),
    "p03r": (f"{B2}/p03_h3ite.png", [], [], "活動 3 H3 重畫版＋耳內式"),
    "p01f": ("h3v4f_p01_a", [], [], "活動 1 H3 從頭構圖（阿嬤耳朵被頭髮蓋住）"),
    "p02f": (f"{B2}/fp02_h3ite.png", [], [], "活動 2 H3 從頭構圖＋耳內式"),
    "p03f": (f"{B2}/fp03_h3ite.png", [], [], "活動 3 H3 從頭構圖＋耳內式"),
}


# 15:4x H3 第 4 輪（參考圖第 2 版，店長是同一個人）選用版 → picks_h3v4/（用 --v4）
PICKS4 = {
    "w01": ("h3v4_w01_b", [], [], "店長形象照（a 眼下、眼尾淡紋）"),
    "w03": ("h3v4_w03_b", [], [], "店長拿助聽器展示（a 眼下淡紋）"),
    "w05": ("h3v4_w05_b", [], [], "店長拿檢查耳機（a 眼下摺痕、門上貼紙）"),
    "x04o": ("h3v4_x04o_a", [], [(1462, 1233, 1949, 1405, 2.5, "paper")], "x04 新構圖：隔音室門開著從側面看"),
    "x04d": ("h3v4_x04d_b", [], [(1261, 1287, 1720, 1430, 2.5, "paper")], "x04 新構圖：不用隔音室，三人圍桌"),
    "x07": ("h3v4_x07_b", [], [], "店長幫爸爸確認耳內式（a 手碰鼻子）"),
    "x12": ("h3v4_x12_b", [], [], "店長接電話（a 魚尾紋）"),
    "x16": ("h3v4_x16_a", [], [(1261, 1290, 2007, 1476, 3.0, "paper")], "店長說明表單；表單假字糊掉"),
    "i03": ("h3v4_i03_a", [], [], "櫃檯迎接長輩"),
    "p04": ("h3v4_p04_a", [], [], "活動 4：店長教阿嬤設定（b 女兒被切掉）"),
    "p05": ("h3v4_p05_c", [], [], "活動 5：門市兌換（a 眼尾魚尾紋、b 孫女被擋、d 眼尾淡紋 → 補拍的 c）"),
}


def cards(k, path):
    import os
    from PIL import Image
    import compose_promo as cp
    photo = Image.open(path).convert("RGB")
    os.makedirs(f"{pv.OUT}/cards", exist_ok=True)
    cp.fb_card(photo, k[:3]).save(f"{pv.OUT}/cards/fb_{k}.jpg", quality=90)
    cp.line_card(photo, k[:3]).save(f"{pv.OUT}/cards/line_{k}.jpg", quality=90)


if __name__ == "__main__":
    if argv and argv[0] == "--v4":
        pv.OUT = "/mnt/hdd/studio/web/picks_h3v4"
        for k in argv[1:] or PICKS4:
            pv.NEW[k] = PICKS4[k]
            path = pv.finish(k)
            if k in ("p04", "p05"):
                cards(k, path)
            print("ok", path, flush=True)
        sys.exit()
    for k in argv or PICKS:
        pv.NEW[k] = PICKS.get(k) or PROMO[k]
        path = pv.finish(k)
        if k in PROMO or k in ("p04", "p05"):
            cards(k, path)
        print("ok", path, flush=True)
