"""11-23 16:5x john：「上線」—— 首頁活動輪播（H3 首頁構圖 hero_1123）＋最新消息「每日聽練」集點活動公告。
- 輪播：309 promo-p01 換成 hp01；新增 promo-hp02～hp04（hp05 兌換照背後白櫃今晚修好再加：--hp05）。排序 1～5 排在一般門市照前面。
  extra 多存活動文案（tag／headline／body／cta），y1web patches/hero_promo_1123 的程式讀它；⚠ 在 y1crm 後台改這幾張會把文案洗掉。
- 公告：kind=event、置頂、不填日期（只填開始日會被當成單日、過了就變灰）→ 內文寫「11 月 20 日起」。
用法（y1crm venv）：/home/john/y1crm/venv/bin/python golive_hero_promo_1123.py [--dry] [--hp05]"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "/home/john/y1crm")
import pymysql  # noqa: E402

import config  # noqa: E402
from api import web_admin as wa  # noqa: E402

H = Path("/mnt/hdd/studio/web/hero_1123")
MEDIA = Path(config.WEB["media_dir"])
NEWS_SLUG = "2026-daily-practice-points"
TAG = "每日聽練 集點活動"
CTA = [{"label": "開始練習", "link": "/practice/"}, {"label": "看活動辦法", "link": f"/news/{NEWS_SLUG}"}]
NOTE, LINK = "每日聽練 7天送10點", "/practice/"
# (鍵, 代稱, 排序, 替代文字, 標題（\n 換行）, 說明)
SLIDES = [
    ("hp01", "promo-p01", 1, "阿嬤和孫女在沙發上一起用手機做每日聽練", "每天 2 分鐘\n聽覺小練習",
     "練完 1 回 1 點，連續練 7 天再送 10 點。登入官網會員練習，點數記在您的帳號裡。"),
    ("hp02", "promo-hp02", 2, "阿公和孫女一起看手機開心大笑", "陪長輩\n一起練",
     "幫長輩打開「每日聽練」、加到手機桌面，每天一起打卡。連續練 7 天再送 10 點。"),
    ("hp03", "promo-hp03", 3, "爸爸早餐後用手機做每日聽練，兒子在旁邊微笑", "早餐後\n練 2 分鐘",
     "找個固定的時間，變成每天的習慣：練完 1 回 1 點，連續天數中斷就從頭算。"),
    ("hp04", "promo-hp04", 4, "店長在門市櫃檯幫阿嬤設定手機，孫女陪在旁邊", "不會設定？\n帶手機來門市",
     "登入會員、把「每日聽練」加到手機桌面，店長一步一步幫您設定好。"),
]
HP05 = ("hp05", "promo-hp05", 5, "店長在櫃檯把兌換的小紙袋交給阿公，孫女在旁邊拍手", "點數可以\n到門市兌換",
        "30 點起就能換保養用品：防耳垢濾網、耳塞、乾燥錠；300 點換電子乾燥盒。")

NEWS_TITLE = "「每日聽練」集點活動開跑：每天 2 分鐘，練完也能集點"
NEWS_SUMMARY = "11 月 20 日起，登入官網會員做「每日聽練」就能集點，點數可以到門市兌換保養用品。"
NEWS_BODY = """**活動日期：11 月 20 日起**

官網的「每日聽練」是一個 2 分鐘左右的聽覺小練習：聽數字、分高低音、數聲音，用手機就能做。現在登入官網會員練習，就能累積點數，點數可以到門市兌換保養用品。

## 怎麼集點

| 怎麼做 | 點數 |
|---|---|
| 每日聽練：一天練完 1 回 | 1 點 |
| 連續練 7 天（中斷就從頭算；14、21 天…每滿 7 天都再送） | 再送 10 點 |
| 線上聽力測驗：保存結果，每個月第一次 | 10 點 |
| 來店打卡：在 Facebook 粉專打卡、給店員看，每個月第一次 | 10 點 |
| 粉專貼文：按讚、留言、分享（綁定 Facebook 的會員） | 每則 1 點 |

## 點數兌換（到門市）

| 點數 | 可以兌換（擇一） |
|---|---|
| 30 點 | 防耳垢濾網、耳塞、乾燥錠、放大鏡 |
| 80 點 | 電池一卡、清潔筆、深層清潔保養 |
| 150 點 | 防丟繩、外出收納盒 |
| 300 點 | 電子乾燥盒 |

## 怎麼開始

1. 登入官網會員（還沒有帳號可以先註冊）。
2. 打開[「每日聽練」](/practice/)，建議加到手機桌面，下次點一下就能練。
3. 每天練一回。點數、加點和兌換的每一筆紀錄，都能在會員頁查到。

不會登入、不會設定？帶手機來門市，我們幫您。

## 注意事項

- 這是聽覺小練習，不是聽力檢查；覺得聽力有變化，請到門市或耳鼻喉科檢查。
- 要登入官網會員練習才會集點；連續天數中斷就從頭算。
- 兌換項目依門市公告，兌換時請出示會員編號。
"""


def promo(headline, body):
    return {"tag": TAG, "headline": headline, "body": body, "cta": CTA}


def main():
    dry = "--dry" in sys.argv
    rows = [HP05] if "--hp05" in sys.argv else SLIDES
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    con = pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor, autocommit=False)
    try:
        with con.cursor() as cur:
            cur.execute(f"SELECT id, slug FROM {wa.TABLE} WHERE kind='slide'")
            have = {r["slug"]: r["id"] for r in cur.fetchall()}
            for key, slug, sort, alt, head, body in rows:
                pr = json.dumps(promo(head, body), ensure_ascii=False)
                if dry:
                    print("（試算）", "更新" if slug in have else "新增", slug, sort, alt)
                    continue
                name = wa.save_image(MEDIA, (H / f"hero_{key}.jpg").read_bytes(), thumb=True, max_edge=wa.SLIDE_MAX_EDGE)
                if slug in have:
                    pid = have[slug]
                    cur.execute(f"UPDATE {wa.TABLE} SET cover=%s, title=%s, sort=%s, status='published', updated_by='claude', "
                                f"extra=JSON_SET({wa.UPLOAD_COVER_KEYS}, '$.focus', 85, '$.note', %s, '$.link', %s, "
                                f"'$.pages', CAST(%s AS JSON), '$.promo', CAST(%s AS JSON)) WHERE id=%s",
                                (name, alt, sort, now, NOTE, LINK, json.dumps(["home"]), pr, pid))
                else:
                    clean = wa.clean_post("slide", {"title": alt, "status": "published", "sort": sort, "slug": slug, "focus": 85,
                                                    "note": NOTE, "link": LINK, "pages": ["home"]})
                    pid = wa.save_post(cur, clean, "claude")
                    cur.execute(f"UPDATE {wa.TABLE} SET cover=%s, updated_by='claude', "
                                f"extra=JSON_SET({wa.UPLOAD_COVER_KEYS}, '$.promo', CAST(%s AS JSON)) WHERE id=%s", (name, now, pr, pid))
                print("輪播", pid, slug, sort, name)
            if "--hp05" not in sys.argv:
                cur.execute(f"SELECT id FROM {wa.TABLE} WHERE kind='event' AND slug=%s", (NEWS_SLUG,))
                if cur.fetchone():
                    print("公告已經有了，略過")
                elif dry:
                    print("（試算）新增公告", NEWS_SLUG)
                else:
                    clean = wa.clean_post("event", {"title": NEWS_TITLE, "summary": NEWS_SUMMARY, "body_md": NEWS_BODY, "slug": NEWS_SLUG,
                                                    "status": "published", "pinned": True, "date_kind": "event"})
                    pid = wa.save_post(cur, clean, "claude")
                    name = wa.save_image(MEDIA, (H / "hero_hp04.jpg").read_bytes(), thumb=True)
                    cur.execute(f"UPDATE {wa.TABLE} SET cover=%s, updated_by='claude', extra={wa.UPLOAD_COVER_KEYS} WHERE id=%s",
                                (name, now, pid))
                    print("公告", pid, NEWS_SLUG, name)
        if not dry:
            con.commit()
    finally:
        con.close()


if __name__ == "__main__":
    main()
