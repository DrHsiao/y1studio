"""john 11-16 09:02 手動截的 Google 街景（/home/john/studio/misc/202611160902/）→ 去掉地圖介面（搜尋框、資訊卡、
分享／關閉、右下控制鈕、下方箭頭）後存成參考照 assets/refs/store_exterior/sv/。
只當參考圖（排列、建材、對面街景）；john 11-16：「我們會加工 google map 的街景」。
用法：/home/john/studio/venv/bin/python clean_streetview.py"""
import os

import cv2
import numpy as np

SRC = "/home/john/studio/misc/202611160902"
DST = "/home/john/studio/series/drama01/assets/refs/store_exterior/sv"
NAMES = {
    "店門1": "sv19_row_mid",        # 元大×2｜105（2019 鐵捲門拉下）｜中天眼鏡｜入口二
    "店門2": "sv19_row_right",      # 中天眼鏡｜入口二｜往右邊巷口的馬路
    "店門3": "sv19_across_a",       # 從門口看對面（羅斯福路對側）
    "店門4": "sv19_across_b",
    "店門5": "sv19_row_left",       # 從門口往左看：元大、往合庫方向
    "店門現況1": "sv25_row",         # 2025-01 現況：左邊鐵捲門、睿聲、中天
    "店門現況2": "sv25_front",       # 2025-01 睿聲招牌近景＋中天
    "右邊巷口1": "sv19_corner_r",    # 大樓右端轉角（拱門）＋巷口
    "右邊巷口2": "sv19_lane_r",      # 從巷口往巷子裡
    "右邊巷口3": "sv19_beyond_r",    # 過了巷口繼續往前
    "右邊巷口4": "sv19_across_r_a",
    "右邊巷口5": "sv19_across_r_b",
    "右邊巷口6": "sv19_back_r",      # 從轉角回頭看整排
    "右邊巷口7": "sv19_corner_r_b",  # 轉角拱門＋馬路
    "左邊巷口1": "sv19_coop",        # 合作金庫＋左邊巷子
    "左邊巷口2": "sv19_left_row",    # 從左端看整排
    "左邊巷口3": "sv19_across_l_a",
    "左邊巷口4": "sv19_across_l_b",
    "左邊巷口5": "sv19_lane_l",      # 左邊巷子的老房子
}


def mask_for(h, w):
    m = np.zeros((h, w), np.uint8)
    m[0:64, 0:400] = 255                       # 搜尋框
    m[56:212, 0:318] = 255                     # 資訊卡（地址、日期）
    m[0:52, w - 165:w] = 255                   # 分享、關閉
    m[h - 205:h, w - 80:w] = 255               # 右下控制鈕
    m[h - 82:h, w - 145:w] = 255               # 圖層縮圖、右下 ×
    m[h - 128:h, int(w * 0.48):int(w * 0.555)] = 255   # 下方前後箭頭
    return m


def main():
    os.makedirs(DST, exist_ok=True)
    for zh, en in NAMES.items():
        img = cv2.imread(f"{SRC}/{zh}.png", cv2.IMREAD_COLOR)
        assert img is not None, zh
        h, w = img.shape[:2]
        out = cv2.inpaint(img, mask_for(h, w), 9, cv2.INPAINT_TELEA)
        cv2.imwrite(f"{DST}/{en}.jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 93])
        print(zh, "→", en, w, h)


if __name__ == "__main__":
    main()
