"""12-09 john「剛發現的問題一併修正」：門外白天劇照共用 st3_front_day 底圖，店裡有陌生人、裝潢不是本店、招牌糊字
→ 用 st2_front.png（乾淨門面定稿：紅牆、沒人）的招牌面＋玻璃門透視貼進去。純 CPU。
用法：venv/bin/python fix_storefront_1209.py <輸出資料夾>   （只輸出，不動 picks）"""
import sys

import cv2
import numpy as np

D = "/mnt/hdd/studio/series/drama01"
SRC = f"{D}/refs/store/canon/st2_front.png"
SIGN = [(177.5, 166.5), (757.5, 167.5), (760, 262.5), (173.5, 261.5)]
GLASS = [(176, 492), (758, 494), (774, 940), (151, 935)]
SS = 4
T = {  # 招牌四角、玻璃四角（左上、右上、右下、左下）、招牌亮度、店內亮度、遮擋（前景人物多邊形）
    "mt01_s01": ([(501, 230.5), (680, 238), (680, 279.5), (501, 271.8)], [(502.5, 319), (664.3, 323), (665, 465.5), (503, 472.8)], .80, 1.10, None),
    "mt01_s02": ([(504.6, 202.3), (668.4, 202.6), (668.4, 238), (504.6, 238.4)], [(507, 280), (657, 280), (657, 416.5), (507.6, 417.4)], .88, 1.12,
                 [(633, 277), (619, 283), (608, 295), (602, 311), (600.5, 331), (605, 349), (614, 363), (627, 372), (622, 381), (609, 388.5),
                  (594, 397), (580, 401.5), (574, 409), (569.5, 421), (569, 440), (760, 440), (760, 277)]),
    "mt01_s12": ([(507, 226.2), (713.4, 227), (713, 270.4), (506.6, 270)], [(512.6, 319.6), (701.2, 319.6), (701, 477.8), (513, 480.8)], .98, 1.15, None),
    "mt02_s01": ([(511, 231.6), (710, 233.6), (710, 274), (511, 274.4)], [(516.6, 321.6), (697.8, 321.2), (697.4, 474), (517, 477)], .90, 1.15, None),
}


def paste(im, src, quad_s, quad_d, gain, keep, warm=1.0, sharp=0.0):
    h, w = im.shape[:2]
    q = np.float32([((x + .5) * SS, (y + .5) * SS) for x, y in quad_d])
    M = cv2.getPerspectiveTransform(np.float32(quad_s), q)
    x0, y0 = int(min(p[0] for p in quad_d)) - 4, int(min(p[1] for p in quad_d)) - 4
    x1, y1 = int(max(p[0] for p in quad_d)) + 5, int(max(p[1] for p in quad_d)) + 5
    M = np.float64([[1, 0, -x0 * SS], [0, 1, -y0 * SS], [0, 0, 1]]) @ M
    sz = ((x1 - x0) * SS, (y1 - y0) * SS)
    big = cv2.warpPerspective(src, M, sz, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    m = np.zeros(sz[::-1], np.float32)
    cv2.fillConvexPoly(m, np.int32(np.round(q - np.float32([x0 * SS, y0 * SS]))), 1.0, cv2.LINE_AA)
    sm = cv2.resize(big, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)
    if sharp:
        sm = sm + sharp * (sm - cv2.GaussianBlur(sm, (0, 0), 1.0))
    m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    sm = np.clip(sm * gain * np.float32([2 - warm, 1.0, warm]), 0, 255)
    a = (m * (1 - keep[y0:y1, x0:x1]))[..., None]
    im[y0:y1, x0:x1] = im[y0:y1, x0:x1] * (1 - a) + sm * a


def main(out):
    src = cv2.imread(SRC)
    for k, (sg, gl, gs, gg, occ) in T.items():
        m, s = k.split("_")
        im = cv2.imread(f"{D}/picks/{m}/{s}.png").astype(np.float32)
        keep = np.zeros(im.shape[:2], np.float32)
        if occ:
            big = np.zeros((im.shape[0] * SS, im.shape[1] * SS), np.float32)
            cv2.fillPoly(big, [np.int32([(x * SS, y * SS) for x, y in occ])], 1.0, cv2.LINE_AA)
            keep = cv2.GaussianBlur(cv2.resize(big, im.shape[1::-1], interpolation=cv2.INTER_AREA), (0, 0), .8)
        paste(im, src, GLASS, gl, gg, keep, warm=1.04)
        paste(im, src, SIGN, sg, gs, np.zeros_like(keep), sharp=.5)
        cv2.imwrite(f"{out}/{k}.png", np.clip(im, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    main(sys.argv[1])
