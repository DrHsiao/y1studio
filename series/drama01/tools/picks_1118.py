"""11-18 早上審今晚重拍（11-17 20:44～11-18 04:59，85 件）→ 每鏡選一版存成定稿 + 許安看得到左耳的鏡頭合成耳內式。
john 11-18：「建議重拍和建議使用的都依照建議，差的不要再顯示了」「不堪用的整理一下」「前面做的耳內型很好，為什麼沒用上去」。
輸出：/mnt/hdd/studio/series/drama01/picks/mtNN/sNN.png（原尺寸）＋ 審片頁 boards/img/p_*.jpg、picks.json、redo.json。
用法：venv/bin/python picks_1118.py <boards 目錄>"""
import glob
import json
import os
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ha_composite as hc  # noqa: E402

O = "/mnt/hdd/studio/output"
P = "/mnt/hdd/studio/series/drama01/picks"
T = os.path.dirname(os.path.abspath(__file__))

# 鏡頭 → (工作 id, 說明, 耳內式參數)；耳內式：("small", 中心, 寬, 角度) 或 ("photo", 中心, 寬, 角度)＝11-17 john 看過的商品照版
PICK = {
    "mt01_s01": ("mt01_s01_b", "清晨光線較暖", None),
    "mt01_s03": ("mt01_s03_a", "兩個人、店長在櫃檯後、招牌在", None),
    "mt01_s05": ("mt01_s05_a", "改提示詞後重拍：只有兩個人，店長在櫃檯後", None),
    "mt01_s06": ("mt01_s06_b", "秀英偏背影，較貼劇本", None),
    "mt01_s07": ("mt01_s07_b", "針線盒、銅頂針、老照片都在", None),
    "mt01_s08": ("mt01_s08_c", "早上重拍：拿上一鏡的老照片當參考，照片接得上；d 版秀英毛衣花紋怪", None),
    "mt01_s09": ("mt01_s09_a", "由臉移到頂針再到水杯，方向順", None),
    "mt01_s10": ("mt01_s10_a", "秀英背對、手搭門把，店長在櫃檯後", None),
    "mt01_s11": ("ab_klein3_mt01_s11", "唯一背景沒有別人的一版（Qwen 完整模式那版背景一排人，john 11-18 指出）", None),
    "mt01_s12": ("mt01_s12_b", "", None),
    "mt02_s01": ("mt02_s01_a", "以凡從右緣入鏡", None),
    "mt02_s02": ("mt02_s02_a", "背影、櫃檯後沒人（左邊多一張電腦桌，平面圖上是小圓桌 → 今晚修圖只換那一塊）", None),
    "mt02_s03": ("mt02_s03_c", "早上重拍：以凡坐長椅、店長在櫃檯後，桌面乾淨沒有機器", None),
    "mt02_s04": ("mt02_s04_c", "早上重拍後裁切：兩版都還看得到嘴，裁到只剩側後腦、右耳和臉頰邊（照劇本）", ("crop", (0, 150), 730)),
    "mt02_s06": ("mt02_s06_a", "b 版背後多一個白袍", None),
    "mt02_s09": ("mt02_s09_a", "", None),
    "mt03_s01": ("mt03_s01_b", "紙袋沒有假字（正面看不到耳內式，劇本本來就是若隱若現）（紙袋上的卡通印花太粗糙 → 今晚只把紙袋改素面）", None),
    "mt03_s04": ("mt03_s04_b", "許安朝右、看到的是右耳（助聽器戴左耳）（店長白袍胸口有字 → 今晚只把白袍改素面）", None),
    "mt03_s06": ("mt03_s06_b", "＋膚色耳內式", ("small", (955, 237), 19, -20)),
    "mt03_s08": ("mt03_s08_a", "＋膚色耳內式（b 版櫃檯後多一個白袍）", ("small", (1095, 321), 8, -20)),
    "mt03_s09": ("mt03_s09_a", "＋膚色耳內式（11-17 你看過的那張）", ("photo", (846, 220), 30, -15)),
    "mt03_s10": ("mt03_s10_b", "走進巷子", None),
    "mt04_s02": ("mt04_s02_b", "只有手、抹布、收據、茶，正是劇本（劇本是涼掉的茶卻在冒煙 → 今晚只去掉熱氣）", None),
    "mt04_s05": ("mt04_s05_b", "a 版背景多一群人", None),
    "mt04_s08": ("mt04_s08_a", "舉到燈下", None),
}
# 今晚兩版都不能用 → 改提示詞重拍（requeue_1118.py，c／d 兩版）
REDO = {  # 11-18 早上第二輪：06:33 重拍 18 件，4 鏡選到、4 鏡還不行、mt04 s03 沒排到
    "mt02_s05": ("早上重拍的兩版店長背影都對了，但店內變成米色木頭裝潢，不是我們紅白色的店", "她站櫃檯後往玻璃門看 → 用你的實景照②（從櫃檯前往玻璃門看）當場景參考圖"),
    "mt03_s03": ("早上重拍 c 版又多一個白袍；d 版只有店長，但背景變成整排貨架的大賣場", "同上，拿 mt01 s11 定稿當場景參考圖，只放一個白盒子"),
    "mt03_s05": ("早上重拍人和店都對了，但兩版蛋餅都畫成酥皮餡餅（模型不會畫蛋餅）", "改成兩人各拿一個白紙袋、蛋餅藏在袋子裡，店長閉嘴嚼"),
    "mt03_s07": ("早上重拍 c 版店內變米色裝潢；d 版店對了，但比讚的變成店長（劇本是許安用手語比讚）", "拿 mt03 s08 定稿當場景參考圖，寫明許安比讚、店長在櫃檯後誇張放慢動作"),
    "mt04_s03": ("早上那輪排在最後，07:48 期限到沒拍到", "今晚 21:00 第一件拍"),
    # 11-18 09:4x john 審 V13＋對照店內實景照
    "mt01_s04": ("前景多一座櫃檯（店裡只有一座，john：「編號04的位置沒有櫃枱」）", "鏡頭放在櫃檯側邊、她背後直接是紅牆 LOGO，前面不放任何桌子"),
    "mt03_s02": ("托盤上兩顆米色的東西不是助聽器（john：「盤中的助聽器不對」；原提示詞寫成耳掛式）", "畫面其他都對 → 用修圖模型只把托盤清空，再貼兩顆膚色耳內式商品照"),
    "mt02_s07": ("背後是木頭貨架＋整排產品盒，真實店內沒有", "拿 mt02 s06 定稿（兩人在黑沙發、背後是櫃檯和紅牆）當場景參考圖"),
    "mt02_s08": ("同 s07，背後木頭貨架＋產品盒", "同 s07"),
    "mt02_s10": ("門邊多一張電腦桌、店長坐在桌旁，真實店內沒有", "用你的店內實景照（從裡面看玻璃門：左邊黑沙發、右邊小圓桌）當參考圖"),
    "mt04_s01": ("木頭桌＋整牆產品盒，不是真實店內", "改在櫃檯後收尾擦檯面（維修間沒有照片，先不拍維修間）"),
    "mt04_s04": ("整間店都不對：米色木頭裝潢、中間一張長椅", "用你的店內實景照當參考圖：秀英坐在左邊黑沙發、臉朝玻璃門"),
    # 11-18 13:2x john
    "mt01_s02": ("秀英走進小巷子（john：「02應該在大馬路上，不是小巷子裡」；門市在大馬路邊）", "改成走在大馬路的人行道上，經過公車站牌、往前指向門市玻璃門，拿門口街景底圖當參考圖"),
    # 11-18 13:3x john：「後面的幾張分鏡愈來愈粗糙」→ 第 4 集多半只拍過一輪，換定稿當場景參考圖、寫細節重拍
    "mt04_s06": ("蛋餅畫成酥皮捲、手太年輕光滑，看起來假", "蛋餅藏在折好的牛皮紙袋裡；手改成許安做早餐、有點粗的手；拿你的店內實景照當背景參考"),
    "mt04_s07": ("背景變成有大片窗戶、電腦螢幕的辦公室，不是我們的店；抽屜裡是線材和工具", "拿 mt01 s11 定稿（店長在紅牆櫃檯後）當場景圖，夜裡只留一盞燈；抽屜只放鑰匙、髮夾、舊收據、橡皮筋"),
    "mt04_s09": ("照片背面畫成一塊平平的黃色色塊，很假；背景同樣是辦公室", "同 s07 的場景；再拿 s08 那張老照片當參考，背面寫明泛黃相紙、捲角、折痕、空白"),
    "mt04_s10": ("人太小、招牌糊，跟 s11 幾乎同一張", "拉近成中景：她從半拉下的鐵捲門底下鑽出來、兩手各提一袋垃圾，臉看得到"),
    "mt04_s11": ("招牌糊、構圖跟 s10 重複", "鏡頭放低、鐵捲門全部拉下，她的背影提垃圾走向大樓盡頭的巷口，遠處垃圾車尾燈"),
}


def src(job):
    c = sorted(glob.glob(f"{O}/20261117/{job}/f_*.png")) + sorted(glob.glob(f"{O}/20261118/{job}/f_*.png"))
    return c[-1]


def legacy_ite():
    """11-17 john 看過的 s09 用的是 11-18 改版前的 composite_ite（商品照版）。"""
    from importlib.machinery import SourceFileLoader
    return SourceFileLoader("hc_old", f"{T}/ha_composite.py.bak-1118").load_module()


def main(boards):
    old = legacy_ite()
    meta = {}
    for key, (job, why, ite) in PICK.items():
        ep, sid = key.split("_")
        im = cv2.imread(src(job))
        if ite and ite[0] == "crop":   # 裁切後放大回原尺寸（劇本要嘴在畫面外，兩版都看得到嘴）
            (x0, y0), w = ite[1], ite[2]
            h0, w0 = im.shape[:2]
            im = cv2.resize(im[y0:y0 + round(w * h0 / w0), x0:x0 + w], (w0, h0), interpolation=cv2.INTER_LANCZOS4)
            im = cv2.addWeighted(im, 1.4, cv2.GaussianBlur(im, (0, 0), 1.2), -0.4, 0)
        elif ite:
            mode, c, w, a = ite
            im = hc.composite_ite_small(im, c, w, angle=a) if mode == "small" else old.composite_ite(im, c, w, a)
        os.makedirs(f"{P}/{ep}", exist_ok=True)
        cv2.imwrite(f"{P}/{ep}/{sid}.png", im)
        th = cv2.resize(im, (960, int(960 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f"{boards}/img/p1118_{key}.jpg", th, [cv2.IMWRITE_JPEG_QUALITY, 84])
        meta[key] = {"label": f"選用 {job.split('_')[-1] if job.startswith('mt') else ('FLUX.3 klein' if 'klein3' in job else 'Qwen 完整模式')}" + (f"：{why}" if why else ""),
                     "web": f"img/p1118_{key}.jpg", "w": th.shape[1], "h": th.shape[0], "src": src(job), "ite": bool(ite) and ite[0] != "crop"}
    json.dump(meta, open(f"{boards}/picks.json", "w"), ensure_ascii=False, indent=1)
    json.dump({k: {"why": a, "fix": b} for k, (a, b) in REDO.items()}, open(f"{boards}/redo.json", "w"), ensure_ascii=False, indent=1)
    print(f"定稿 {len(meta)} 鏡（含耳內式 {sum(v['ite'] for v in meta.values())} 鏡）、重拍 {len(REDO)} 鏡")


if __name__ == "__main__":
    main(sys.argv[1])
