"""把 finish_web.py 定稿的輪播照片放上官網「首頁輪播」（y1crm 官網管理同一套：clean_post → save_post → save_image 2000px → 封面）。
11-19 john 同意上線。已經有同樣說明的輪播就略過（可重跑）。
用法（在 y1crm 目錄）：/home/john/y1crm/venv/bin/python /home/john/studio/web/upload_slides.py [--dry] [--replace 鏡頭,鏡頭]
--replace：已上傳的換成 finish_web.py 新定稿的照片（同一筆、同一個網址代稱），並重新發佈（11-19 x11 手怪換版用）。
11-22 john 核准：17 張換成 H3 第 5 輪（picks_h3v5 → picks/），照片說明、手機版位置跟著新構圖。"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "/home/john/y1crm")
import pymysql  # noqa: E402

import config  # noqa: E402
from api import web_admin as wa  # noqa: E402

P = Path("/mnt/hdd/studio/web/picks")
MEDIA = Path(config.WEB["media_dir"])
# (定稿檔, 照片說明＝替代文字, 排序, 手機版保留位置, 圖角小字, 出現在哪些頁面)
# 手機版保留位置只能用 y1crm web_admin.SLIDE_FOCUS 的 25／50／70／85（後台下拉選單）。
# 11-19 john：「輪播圖的「情境示意」字樣刪除」→ 圖角小字都空白；「每個子主題的上方也用輪播」→ 每張勾頁面。
# 有虛構客人、家人的照片不放「好評分享」（那一頁是真實客人的評論）。
SLIDES = [
    ("w01", "店長在門市的諮詢室", 10, 50, "", ["home", "about", "share", "faq", "member"]),
    ("i02", "到府服務：店長拿充電盒向阿嬤說明，孫女在旁邊", 20, 50, "", ["home", "services", "booking"]),
    ("w04", "店長坐在諮詢桌前，歡迎客人", 30, 70, "", ["home", "services", "booking", "faq"]),
    ("i04", "一家人喝茶聊天，爺爺開心大笑", 40, 70, "", ["home", "column"]),
    ("w06", "店長在門市入口歡迎客人", 50, 70, "", ["home", "about", "store", "share"]),
    ("w02", "店長在門市櫃檯前", 60, 70, "", ["home", "about", "store"]),
    ("w03", "店長手上拿著一顆耳掛型助聽器說明", 110, 70, "", ["products"]),
    ("w05", "店長拿著聽力檢查用的耳機", 120, 70, "", ["hearing"]),
    ("w07", "店長的半身照", 130, 50, "", ["about", "share", "faq"]),
    ("i03", "店長在櫃檯迎接長輩和女兒，遞上一杯溫水", 140, 70, "", ["services", "subsidy"]),
    # 11-19 白天場新拍（queue_web_1119.py → finish_web.py）
    ("x01", "店長站在大馬路邊的門市門口", 210, 70, "", ["store", "about"]),
    ("x02", "早上開門前的門市店內", 220, 70, "", ["store", "about"]),
    ("x03", "長輩在隔音室裡戴耳機做聽力檢查，女兒在門口陪著", 230, 50, "", ["hearing", "services"]),
    ("x04", "長輩在隔音室做聽力檢查，店長和女兒在外面看著", 240, 50, "", ["hearing", "services"]),
    ("x05", "店長用軟布保養助聽器", 250, 50, "", ["services", "care"]),
    ("x07", "店長拿鏡子讓長輩看耳朵裡的助聽器，女兒陪在旁邊", 260, 50, "", ["products", "services"]),
    ("x08", "阿嬤戴著助聽器照鏡子，孫女陪在旁邊", 270, 70, "", ["products"]),
    ("x09", "把助聽器放進充電盒", 280, 70, "", ["care", "products"]),
    ("x10", "阿公用軟布擦拭助聽器，孫子在旁邊看", 290, 70, "", ["care"]),
    ("x11", "女兒幫媽媽用手機預約", 300, 70, "", ["booking"]),
    ("x12", "店長接電話記下預約", 310, 70, "", ["booking", "faq"]),
    ("x13", "爸爸和女兒在公園長椅上聊天", 320, 70, "", ["column"]),
    ("x14", "阿嬤和孫女一起視訊聊天", 330, 70, "", ["column"]),
    ("x16", "店長向長輩和兒子說明申請表單", 340, 70, "", ["subsidy", "services"]),
    ("x15", "阿公牽著孫女在河濱散步", 335, 70, "", ["column"]),
    ("x17", "女兒陪爸爸填寫補助申請表", 345, 70, "", ["subsidy"]),
]
SLUG = {k: f"home-{k}" for k in ("w01", "i02", "w04", "i04", "w06", "w02")}   # 11-19 06:3x 第一批的代稱


def main():
    dry = "--dry" in sys.argv
    replace = set(sys.argv[sys.argv.index("--replace") + 1].split(",")) if "--replace" in sys.argv else set()
    con = pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor, autocommit=False)
    try:
        with con.cursor() as cur:
            cur.execute(f"SELECT title FROM {wa.TABLE} WHERE kind='slide'")
            have = {r["title"] for r in cur.fetchall()}
            cur.execute(f"SELECT id, slug, extra FROM {wa.TABLE} WHERE kind='slide'")
            have = {r["slug"]: r for r in cur.fetchall()}
            for key, alt, sort, focus, note, pages in SLIDES:
                slug = SLUG.get(key, f"slide-{key}")
                if slug in have and key in replace:   # 換照片：存新圖、換封面、重新發佈
                    r = have[slug]
                    if dry:
                        print("（試算）換照片", r["id"], key)
                        continue
                    name = wa.save_image(MEDIA, (P / f"{key}.png").read_bytes(), thumb=True, max_edge=wa.SLIDE_MAX_EDGE)
                    # 11-21：換照片時手機版裁切位置（focus）也跟著新構圖更新；11-22：照片說明（替代文字）也換成新構圖的
                    cur.execute(f"UPDATE {wa.TABLE} SET cover=%s, title=%s, status='published', updated_by=%s, "
                                f"extra=JSON_SET({wa.UPLOAD_COVER_KEYS}, '$.focus', %s) WHERE id=%s",
                                (name, alt, "claude", datetime.now().strftime("%Y-%m-%d %H:%M"), focus, r["id"]))
                    print("換照片", r["id"], key, name)
                    continue
                if slug in have:            # 已經上傳過：只更新出現的頁面
                    r = have[slug]
                    x = json.loads(r["extra"]) if isinstance(r["extra"], (str, bytes)) else (r["extra"] or {})
                    if set(x.get("pages") or ["home"]) != set(pages):
                        print(("（試算）" if dry else "") + "更新頁面", r["id"], key, x.get("pages") or ["home"], "→", pages)
                        if not dry:
                            cur.execute(f"UPDATE {wa.TABLE} SET extra=JSON_SET(extra, '$.pages', CAST(%s AS JSON)), updated_by='claude' "
                                        f"WHERE id=%s", (json.dumps(pages), r["id"]))
                    continue
                clean = wa.clean_post("slide", {"title": alt, "status": "published", "sort": sort, "slug": slug,
                                                "focus": focus, "note": note, "pages": pages})
                if dry:
                    print("（試算）新增", key, clean["slug"], clean["extra"])
                    continue
                pid = wa.save_post(cur, clean, "claude")
                name = wa.save_image(MEDIA, (P / f"{key}.png").read_bytes(), thumb=True, max_edge=wa.SLIDE_MAX_EDGE)
                cur.execute(f"UPDATE {wa.TABLE} SET cover=%s, updated_by=%s, extra={wa.UPLOAD_COVER_KEYS} WHERE id=%s",
                            (name, "claude", datetime.now().strftime("%Y-%m-%d %H:%M"), pid))
                print("已上傳", pid, key, name, alt, pages)
        con.commit()
    finally:
        con.close()


if __name__ == "__main__":
    main()
