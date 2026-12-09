"""11-21：web4（FLUX.2 [dev] 15 張）定稿預覽——不動官網現用的 picks/，輸出到 picks_web4/，給 john 看新舊對照。
john 點頭後才把 NEW 併進 finish_web.PICKS、跑 finish_web --up lanczos、upload_slides --replace。
框的座標＝FLUX.2 原圖 1600×896。用法：/home/john/studio/venv/bin/python preview_web4_1121.py [鏡頭 …]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finish_web as fw  # noqa: E402

fw.OUT = "/mnt/hdd/studio/web/picks_web4"

# 鏡頭 → (工作 id, 抹掉的框, 糊掉的框 (x0, y0, x1, y1[, 糊的程度]), 說明)
NEW = {
    "w01": ("web4_w01_f2d_a", [], [], ""),
    "w02": ("web4_w02_f2d_a", [], [], ""),
    "w03": ("web4_w03_f2d_a", [], [(1300, 0, 1600, 110)], "糊掉右上牆面的英文字"),
    "w04": ("web4_w04_f2d_a", [], [], ""),
    "w05": ("web4_w05_f2d_a", [], [], "重拍中：耳機造型怪、耳罩有假字"),
    "w06": ("web4_w06_f2d_a", [], [], ""),
    "w07": ("web4_w07_f2d_a", [], [], ""),
    "x01": ("web4_x01_f2d_a", [], [(555, 45, 820, 285, 12), (15, 145, 550, 300)], "糊掉隔壁招牌（銀行招牌套到我們的標誌、眼鏡行字錯）"),
    "x04": ("web4_x04_f2d_a", [(1255, 655, 1285, 712)], [], "抹掉白袍胸口的淡字"),
    "x05": ("web4_x05_f2d_a", [], [], ""),
    "x12": ("web4_x12_f2d_a", [], [], "重拍中：多一隻手"),
    "i02": ("web4_i02_f2d_a", [], [], ""),
    "i03": ("web4_i03_f2d_a", [], [], ""),
    "x07": ("web4_x07_f2d_a", [], [], "重拍中：店長把助聽器戴到自己耳朵"),
    "x16": ("web4_x16_f2d_a", [], [(640, 545, 760, 592, 2.5), (700, 585, 905, 640, 1.3), (700, 640, 852, 718, 1.3)], "糊掉表單上的假字"),
}

if __name__ == "__main__":
    for k in sys.argv[1:] or NEW:
        job, erase, soften, _ = NEW[k]
        old = fw.PICKS[k]
        fw.PICKS[k] = (job, None, erase, soften) + tuple(old[4:])
        print("ok", fw.finish(k, "lanczos"), flush=True)
