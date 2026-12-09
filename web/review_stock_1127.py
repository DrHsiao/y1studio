"""11-27 john：好評分享改真實照片——「櫃枱你可以從照片中找到，修個圖就好。其他東西都可以去找圖庫。」
圖庫部分：Pexels（Pexels License：可商用、不用標作者；照片裡沒有人，所以沒有「暗示代言」的問題）。
我用一般網頁搜尋找候選、下載預覽逐張看過，挑出沒有人／手、沒有可讀的字和品牌的；這裡下載高解析、照官網圖庫同一套
（y1crm api/stock_art.process：3:2、1600×1067、微暖色調）處理，存到 OUT（還不動官網）。
主題 → 照片池（POOLS）給 review_photo_swap_1127.py 分配。沒放進 y1crm 共用的 stock_library.json（免得粉專自動配圖挑到）。
用法：/home/john/y1crm/venv/bin/python -I review_stock_1127.py"""
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, "/home/john/y1crm")
from api import stock_art  # noqa: E402

OUT = "/mnt/hdd/studio/output/review_photo_1127"
UA = "y1crm-stock-import/1.0 (hearing aid store website)"

TEA = [5946774, 370018, 15675493, 28908104, 405238, 29141211]
TEAPOT = [13008735, 15675497, 1470008, 1001805, 19632313, 33118330]
TEASET2 = [219897, 229493, 15318692, 18891504]                      # 兩人份的茶（像朋友聊天）
FLOWERS = [8976495, 7488140, 6633446, 11522894, 4272614, 4272611, 17350299, 4272615]
FRUIT = [7703345, 7703351, 33961303, 5946055]
COOKIES = [11833309, 15440309, 3750709, 2377474, 2171643]
PLANT = [2647714, 9707347, 2326115, 834657, 2350427, 6107014, 5331915, 1084188, 1470171, 796620, 776656, 16771338,
         1118154, 1445416]
GLASSES = [4736086, 19774332, 10837842, 6775327]
NOTEBOOK = [4195328, 5797899, 5797900, 64776, 606539]
CLIPBOARD = [6192334, 6193134, 5420903, 8250906]
HOURGLASS = [1178683, 1128255, 4397907]
BIRD = [268496, 70069, 532993, 106687, 36589841, 4672323, 31243966]
CHIME = [12181261, 2925015]
TEDDY = [17206450, 362685]
GIFT = [7410461, 13930487, 4397882, 4397879, 6831673]
CARE = [7303903, 7193653, 93396]                                    # 刷子毛巾、檯燈、螺絲起子
MISC = [7241444, 34835217, 5603269]                                 # 耳機（要再確認沒有品牌）、草帽、針織衫

POOLS = {   # 評論主題（queue_review_still_batch_1127.py 的分類）→ 照片池
    "maint": CARE[:1] + HOURGLASS + NOTEBOOK[:1] + PLANT[5:8] + TEA[:2],
    "test": CLIPBOARD + NOTEBOOK[:1] + MISC[:1],
    "explain": NOTEBOOK + GLASSES[:3] + TEASET2,
    "fix": CARE + CLIPBOARD[2:] + PLANT[12:13],
    "patient": HOURGLASS + TEA[1:2] + TEA[4:] + PLANT[7:10],
    "wear": BIRD + CHIME + GLASSES[3:],
    "family": TEAPOT[:3] + FRUIT[1:3] + MISC[2:] + GLASSES[3:],
    "friend": TEASET2 + TEAPOT[4:],
    "kid": TEDDY + GIFT[3:4] + PLANT[12:13],              # 11-27 泰迪熊看書那張書頁有字剔除 → 補粉紅禮物盒、多肉小盆景
    "gift": GIFT[:1] + GIFT[4:],
    "warm": FLOWERS + FRUIT + COOKIES + PLANT[:5] + PLANT[10:12] + TEA[2:4] + TEAPOT[3:4] + GIFT[1:4] + MISC[1:2],
}
ALL = sorted({i for v in POOLS.values() for i in v})


def credit(i):
    return {"id": f"px-{i}", "source": "Pexels", "url": f"https://www.pexels.com/photo/{i}/",
            "license": "Pexels License", "license_url": "https://www.pexels.com/license/"}


def main():
    os.makedirs(OUT, exist_ok=True)
    bad = []
    for i in ALL:
        f = f"{OUT}/px-{i}.jpg"
        if os.path.exists(f):
            continue
        url = f"https://images.pexels.com/photos/{i}/pexels-photo-{i}.jpeg?auto=compress&cs=tinysrgb&w=1920"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read(30_000_000)
            open(f, "wb").write(stock_art.process(data))
        except Exception as e:  # noqa: BLE001
            bad.append((i, str(e)[:80]))
        time.sleep(0.4)
    json.dump({"pools": POOLS, "credits": {str(i): credit(i) for i in ALL}}, open(f"{OUT}/stock.json", "w"), indent=1)
    print(f"照片 {len(ALL)} 張，失敗 {len(bad)}", bad)


if __name__ == "__main__":
    main()
