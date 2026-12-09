"""官網形象照定稿：選版 → 抹掉假字／廠牌 → 放大 2 倍 → 白袍繡字 → 存原檔（PNG）＋網站用 2000px WebP。
john 11-18：「就用修飾過的店長，模仿其他醫療事業模特兒的動作。白袍上绣「韻譯助聽器」、「洪婕羚」不用太大看的出來即可」
座標都用 1280×720 原圖的座標寫（放大後自動 ×2）。
用法：/home/john/studio/venv/bin/python finish_web.py [--up lanczos|esrgan] [鏡頭 …]"""
import glob
import hashlib
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from embroider import embroider2  # noqa: E402
from skinfix import fix as skinfix  # noqa: E402

OUT = "/mnt/hdd/studio/web/picks"
ESRGAN = "/home/john/studio/ComfyUI/models/upscale_models/RealESRGAN_x2plus.pth"

# 11-21 起 web4_*（FLUX.2 [dev]，1600×896）的框用 1600×896 座標；定稿一律 --up lanczos（不用 RealESRGAN）
# 鏡頭 → (工作 id, 繡字 (中心 x, y, 寬, 角度) 或 None, 要抹掉的框 [(x0, y0, x1, y1)], 要再糊一點的框 [(x0, y0, x1, y1)], 用途, 手機版保留位置, 圖角小字)
PICKS = {
    # 11-19 john：「第1張也拿掉」（繡字）
    "w01": ("web_w01_e", None, [], [], "輪播 1：雙手抱胸", 75, ""),
    # 11-19 john：「不行的圖就不要绣」→ 側身、側轉的（i02、w02）字貼上去不自然，不繡
    "i02": ("web_i02_e", None, [], [], "輪播 2：到府配戴", 70, "情境示意"),
    # 11-19 john：「第3張的绣字也拿掉」→ 輪播 6 張都不繡
    "w04": ("web4_w04_f2d_a", None, [], [], "輪播 3：坐在諮詢桌前歡迎（11-21 john 核准換 FLUX.2 版；舊 web_w04_k）", 70, ""),
    # 11-19 預覽：拿助聽器的手在畫面中間，電腦版會被標題襯底蓋住 → 不放輪播，留給商品頁
    "w03": ("web_w03_e", None, [(634, 292, 641, 333)], [], "子頁（助聽器介紹）：拿助聽器展示", 70, ""),
    # 11-19 子頁面輪播（john：「每個子主題的上方也用輪播」）：昨晚留下的幾張；都不繡字
    "w05": ("web_w05_f", None, [(241, 673, 286, 685)], [], "子頁（聽力測驗）：拿聽力檢查耳機（抹掉檢查儀廠牌）", 70, ""),
    "w07": ("web4_w07_f2d_a", None, [], [], "子頁（關於我們）：半身肖像（11-21 FLUX.2 版，人在左邊；舊 web_w07_f）", 50, ""),
    "i03": ("web_i03_k", None, [], [(560, 55, 900, 145), (540, 135, 615, 385)], "子頁（服務項目）：櫃檯迎接長輩夫妻（糊掉亂碼 logo、海報）", 70, ""),
    "i04": ("web_i04_e", None, [], [], "輪播 4：全家喝茶聊天", 65, "情境示意"),
    # 11-19 john：「輪播第5張的绣字拿掉」
    "w06": ("web4_w06_f2d_a", None, [], [], "輪播 5：門口歡迎（11-21 FLUX.2 版；舊 web_w06_e 右上海報要糊）", 70, ""),
    "w02": ("web4_w02_f2d_a", None, [], [], "輪播 6：櫃檯拿平板（11-21 FLUX.2 版；舊 web_w02_f）", 70, ""),
    # 11-19 子頁面新照片（queue_web_1119.py）；都不繡字
    "x01": ("web4_x01_f2d_a", None, [], [(555, 45, 820, 285, 12), (15, 145, 550, 300)], "服務據點：店長在門市門口（11-21 FLUX.2 版；糊掉套到我們標誌的銀行招牌、字錯的眼鏡行；框是 1600×896 座標）", 70, ""),
    "x02": ("web2_x02_k", None, [], [(670, 350, 800, 520)], "服務據點：早上空無一人的店內（糊掉櫃檯貼紙）", 70, ""),
    "x03": ("web2_x03_f", None, [], [(1160, 120, 1280, 230)], "聽力測驗：長輩在隔音室舉手（糊掉窗上告示）", 70, ""),
    "x04": ("web2_x04_k", None, [], [], "聽力測驗：店長操作聽力檢查儀", 85, ""),
    "x05": ("web2_x05_f", None, [], [], "服務項目：店長保養助聽器", 85, ""),
    "x07": ("web2_x07_k", None, [], [], "助聽器介紹：店長幫長輩戴助聽器", 70, ""),
    "x08": ("web2_x08_k", None, [], [], "助聽器介紹：阿嬤戴著助聽器照鏡子", 85, ""),
    "x09": ("web2_x09_k", None, [], [], "使用小教室：把助聽器放進充電盒", 70, ""),
    "x10": ("web2_x10_f", None, [], [], "使用小教室：阿公用軟布擦助聽器", 70, ""),
    "x11": ("web2_x11_e", None, [], [], "線上預約：女兒幫媽媽用手機預約（11-19 john：f 版手很怪 → 換 e 版，雙手拿手機）", 70, ""),
    "x12": ("web2_x12_e", None, [], [(660, 600, 805, 650, 1.6)], "線上預約：店長接電話記預約（11-19 john：k 版多一隻手壓在本子上 → 換 e 版；糊掉夾板上的假字）", 85, ""),
    "x13": ("web2_x13_f", None, [], [], "聽力專欄：長輩夫妻在公園長椅聊天（11-19 e 版兩人交握的手指糾在一起 → 換 f 版）", 70, ""),
    "x14": ("web2_x14_f", None, [(628, 618, 684, 648)], [], "聽力專欄：阿嬤和家人視訊（抹掉平板背面的亂碼字）", 70, ""),
    "x16": ("web2_x16_k", None, [], [(540, 70, 910, 150)], "補助小幫手：店長幫長輩說明表單（糊掉亂碼 logo）", 85, ""),
    # 11-19 下午補做（手都放大檢查過）
    "x15": ("web2_x15_k", None, [], [], "聽力專欄：阿公牽孫女在河濱散步（f／y 版孫女耳朵上也有助聽器、e 版兩人戴耳麥）", 70, ""),
    "x17": ("web2_x17_f", None, [(758, 600, 826, 618)], [], "補助小幫手：女兒陪爸爸填申請表（抹掉本子邊的黑色怪東西；e 版耳朵疊兩顆助聽器、k 版手纏在一起）", 70, ""),
}

# 11-19 john：「首頁那張照片的臉上光澤怪怪的」→ 這些鏡頭的臉做膚質修正（skinfix.py）
SKINFIX = set()   # 11-19 17:0x john：「現在更怪」→ 撤回（臉比頭髮糊、顆粒壓縮後像髒污）；skinfix.py 不要再用


def src(job):
    return sorted(glob.glob(f"/mnt/hdd/studio/output/20261[12]??/{job}/f_*.png"))[-1]   # 11-20：過午夜的工作放在隔天資料夾


_model = None


def upscale(im, how):
    if how == "lanczos":
        up = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
        return cv2.addWeighted(up, 1.25, cv2.GaussianBlur(up, (0, 0), 1.0), -0.25, 0)
    global _model
    import torch
    import spandrel
    if _model is None:
        torch.set_num_threads(24)
        _model = spandrel.ModelLoader().load_from_file(ESRGAN).eval()
    x = torch.from_numpy(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).permute(2, 0, 1).float().div(255)[None]
    with torch.inference_mode():
        y = _model(x)[0].clamp(0, 1).permute(1, 2, 0).numpy()
    return cv2.cvtColor((y * 255).round().astype(np.uint8), cv2.COLOR_RGB2BGR)


def finish(key, how):
    job, emb, erase, soften, _, _, _ = PICKS[key]
    im = cv2.imread(src(job))
    for x0, y0, x1, y1 in erase:          # 機身假字、儀器廠牌：用周圍的顏色補
        m = np.zeros(im.shape[:2], np.uint8)
        m[y0:y1, x0:x1] = 255
        im = cv2.inpaint(im, m, 2, cv2.INPAINT_TELEA)
    for x0, y0, x1, y1, *sg in soften:    # 背景的招牌、海報字：再糊一點到看不出筆畫（邊緣羽化，不留接縫）；第 5 個值＝糊的程度（前景小字用小一點）
        s = sg[0] if sg else 6
        m = np.zeros(im.shape[:2], np.float32)
        m[y0:y1, x0:x1] = 1
        m = cv2.GaussianBlur(m, (0, 0), min(s, 3))[..., None]
        im = (im * (1 - m) + cv2.GaussianBlur(im, (0, 0), s) * m).round().astype(np.uint8)
    # 放大後、繡字前的快取（調繡字時不用重跑放大）；檔名帶原圖＋抹掉／糊掉的框，框改了自動重做
    tag = hashlib.md5(repr((src(job), erase, soften, how)).encode()).hexdigest()[:8]
    base = f"{OUT}/{key}_base_{tag}.png"
    if os.path.exists(base):
        up = cv2.imread(base)
    else:
        up = upscale(im, how)
        os.makedirs(OUT, exist_ok=True)
        cv2.imwrite(base, up)
    if key in SKINFIX:                    # 11-19：臉像上油的塑膠 → 皮膚改柔和放大＋自然膚質
        up, _ = skinfix(im, up)
    if emb:
        x, y, w, a = emb      # 11-19 john：「绣字很不自然」→ v2（粗黑、淺一點的繡線色、跟白袍明暗、輕微順皺褶、柔邊、顆粒）
        up = embroider2(up, (2 * x, 2 * y), 2 * w * 0.9, a, font="sansb", disp=1.0, soft=0.7, opacity=0.94)
    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(f"{OUT}/{key}.png", up)
    web = cv2.resize(up, (2000, round(2000 * up.shape[0] / up.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f"{OUT}/{key}_2000.webp", web, [cv2.IMWRITE_WEBP_QUALITY, 88])
    return f"{OUT}/{key}.png"


# 11-22 21:0x john 核准上線：這些鏡頭官網改用 H3 第 5 輪（/mnt/hdd/studio/web/picks_h3v5/ → 複製到 picks/），
# 這支（FLUX／舊工作）不要再重做它們，否則會把 H3 照片蓋回舊版。真的要重做加 --force。
H3_LIVE = {"w01", "i02", "i04", "w03", "w05", "x03", "x04", "x05", "x07", "x08", "x10", "x12", "x13", "x14", "x16", "x17", "i03",
           "p01", "p02", "p03", "p04", "p05"}

if __name__ == "__main__":
    args = sys.argv[1:]
    force = "--force" in args
    if force:
        args.remove("--force")
    how = "esrgan"
    if "--up" in args:
        i = args.index("--up")
        how = args[i + 1]
        del args[i:i + 2]
    for k in args or PICKS:
        if k in H3_LIVE and not force:
            print("略過（官網已改用 H3 第 5 輪）", k, flush=True)
            continue
        print("ok", finish(k, how), flush=True)
