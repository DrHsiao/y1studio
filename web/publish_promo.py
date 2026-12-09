"""每日聽練集點活動上線（compose_promo.py 做好圖、john 看過預覽點頭之後才跑）。
11-19 john：「斷掉就從頭算，細部規則以後再加。做幾張宣傳給 Facebook、LINE 和首頁輪播廣告。排入工作室行程」
做三件事（都可重跑，已經有的略過）：
  1. 首頁／子頁輪播：promo 照片加圖角小字「每日聽練 7天送10點」、點了連到 /practice/（start_date＝上線日）
  2. 粉專草稿：照 FB_PLAN 的日期各放一則（圖卡＝compose 的 fb_*.jpg），**不勾選**＝不會自動發，john 在 CRM「粉專貼文」按發佈
     （週末不發：日期都排平日；發文前檢查 fb_drafts.check 有錯誤就不放）
  3. LINE：y1crm 沒有群發功能 → 輸出 line_*.jpg＋文字到 promo/line/，john 用 LINE 官方帳號後台群發
11-22 john 核准上線（照片、圖卡換 H3 第 5 輪）：①H3 授權要標示機器生成 → 每則粉專貼文 hashtag 前、LINE 文末加 AI_NOTE（照片本身不加字）
②「5 則照排＋1 則多圖」→ ALBUM：第二套 6 張方形圖做成一則左右滑動的多圖貼文（card_meta.album；y1crm fb_page.publish_photos）。
用法（在 y1crm 目錄）：/home/john/y1crm/venv/bin/python /home/john/studio/web/publish_promo.py [--dry] [--start 2026-11-23]"""
import json
import shutil
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, "/home/john/y1crm")
import pymysql  # noqa: E402

import config  # noqa: E402
from api import fb_drafts, web_admin as wa  # noqa: E402

PICKS = Path("/mnt/hdd/studio/web/picks")      # compose_promo → finish_web 放大後的 {鏡頭}.png
PROMO = Path("/mnt/hdd/studio/web/promo")
MEDIA = Path(config.WEB["media_dir"])
NOTE, LINK = "每日聽練 7天送10點", "/practice/"
PRACTICE = "https://y1ear.com/practice/"

# 輪播：(鏡頭, 替代文字, 排序, 手機版保留位置, 頁面)。首頁最多 6 張：p01 排第一（排序 5），原本第 6 張（w02）會暫時擠掉
SLIDES = [
    ("p01", "長輩在家用手機做每日聽練", 5, 50, ["home", "member", "hearing"]),
    ("p02", "孫女陪阿公一起用手機做每日聽練", 6, 50, ["member", "column", "hearing"]),
    ("p04", "店長在櫃檯幫長輩設定手機上的每日聽練", 7, 70, ["member", "services", "store"]),
]

# 粉專：(第幾個平日, 鏡頭, 主題, 本文)。頁尾（官網連結）由 fb_drafts.add_footer 加，hashtag 留在最後。
# John 11-19：推廣時說「按讚、留言、分享」才有分（實際只算留言，見 y1web docs/會員集點.md）→ 第一則照他的說法寫。
FB_PLAN = [
    (0, "p01", "每日聽練集點活動開始", f"""每天 2 分鐘的聽覺小練習，現在練完也能集點了！🎧

官網的「每日聽練」用手機就能做：聽數字、分高低音、數聲音，大約 2 分鐘一回。
・每天練完 1 回：1 點
・連續練 7 天：再送 10 點（中斷就從頭算）
・點數可以到門市兌換（兌換項目依門市公告）

先登入官網會員再練，點數才會記到您的帳號，每一筆在會員頁都查得到。綁定 Facebook 的會員，在粉專貼文按讚、留言、分享也能累積點數喔 😊
開始練習：{PRACTICE}

※ 這是聽覺練習，不是聽力檢查；覺得聽力有變化，請到門市或耳鼻喉科檢查。

#每日聽練 #集點活動 #睿聲助聽器中正店"""),
    (2, "p02", "陪爸媽一起練每日聽練", f"""家裡長輩戴助聽器，可以陪他每天練 2 分鐘 👨‍👩‍👧

「每日聽練」用手機就能做，練完會打卡、看得到連續練了幾天。登入官網會員再練，每天 1 點，連續 7 天再送 10 點。
幫爸媽打開網頁、加到手機桌面，下次點一下就能練：{PRACTICE}

#每日聽練 #陪爸媽 #睿聲助聽器中正店"""),
    (4, "p04", "不會設定每日聽練？到門市幫您", f"""想參加每日聽練集點，但不會登入、不會設定？

帶手機來門市，我們幫您登入官網會員、把「每日聽練」放到手機桌面，也教您在哪裡看點數。
來之前可以先線上預約，比較不用等 😊

#每日聽練 #集點活動 #睿聲助聽器中正店"""),
    (6, "p03", "把每日聽練變成每天的小習慣", f"""早餐後、看新聞前，花 2 分鐘做一回聽覺小練習 ☕

每天練完 1 回就打卡：連續 7 天再送 10 點，中斷就從頭算，所以找個固定的時間最容易記得。
今天就開始：{PRACTICE}

#每日聽練 #每天的小習慣 #睿聲助聽器中正店"""),
    (8, "p05", "集點可以到門市兌換", f"""每日聽練、線上聽力測驗、來店打卡、粉專留言都能集點，點數可以到門市兌換 🎁

登入官網會員頁，每一筆加點、兌換和原因都查得到。兌換項目依門市公告，歡迎來店詢問。

#集點活動 #每日聽練 #睿聲助聽器中正店"""),
]

AI_NOTE = "（圖片由 AI 生成）"


def with_ai(body: str) -> str:
    """AI_NOTE 放在 hashtag 那行前面（沒有 hashtag 就放最後）。"""
    i = body.rfind("\n\n#")
    return body.rstrip() + "\n\n" + AI_NOTE if i < 0 else body[:i] + "\n\n" + AI_NOTE + body[i:]


# 多圖貼文：(第幾個平日, 主題, 本文, 第二套圖檔)。11-24（第 1 個平日）發，跟第 1 則隔一天。
ALBUM = (1, "每日聽練集點活動一次看懂", f"""【每日聽練 集點活動】一次看懂，左右滑動看 6 張 👉

① 每天 2 分鐘聽覺小練習，練完 1 回 1 點
② 連續練 7 天，第 7 天再送 10 點（中斷就從頭算）
③ 點數可以到門市兌換
④ 線上聽力測驗、來店打卡、粉專留言也能集點
⑤ 不會設定？帶手機來門市，我們幫您
⑥ 陪爸媽一起練，每天一起打卡

先登入官網會員再練，點數才會記到您的帳號：{PRACTICE}

※ 這是聽覺練習，不是聽力檢查；覺得聽力有變化，請到門市或耳鼻喉科檢查。

#每日聽練 #集點活動 #睿聲助聽器中正店""", [f"set2/sq{i}.jpg" for i in range(1, 7)])

LINE_PLAN = [
    (0, "p01", f"""【每日聽練 集點活動開始了】
每天 2 分鐘聽覺小練習，練完也能集點：
・每天練完 1 回 1 點
・連續 7 天再送 10 點（中斷從頭算）
先登入官網會員再練習，點數才會記到您的帳號 👉 {PRACTICE}
不會設定？帶手機來門市，我們幫您。"""),
    (5, "p04", f"""【每日聽練 集點】這週練了幾天了呢？
連續 7 天再送 10 點，點數在官網會員頁都查得到。
不會登入、不會看點數，帶手機來門市我們幫您 😊
👉 {PRACTICE}"""),
]


def weekdays(start: date, n: int) -> date:
    """start 之後（含）的第 n 個平日（週末不發，見 feedback-fb-posts-weekday-dedup）。"""
    d, k = start, -1
    while True:
        if d.weekday() < 5:
            k += 1
            if k == n:
                return d
        d += timedelta(days=1)


def main():
    dry = "--dry" in sys.argv
    start = date.fromisoformat(sys.argv[sys.argv.index("--start") + 1]) if "--start" in sys.argv else date.today()
    con = pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor, autocommit=False)
    try:
        with con.cursor() as cur:
            # 1. 輪播
            cur.execute(f"SELECT slug FROM {wa.TABLE} WHERE kind='slide'")
            have = {r["slug"] for r in cur.fetchall()}
            for key, alt, sort, focus, pages in SLIDES:
                slug = f"promo-{key}"
                if slug in have:
                    print("輪播已經有了", slug)
                    continue
                clean = wa.clean_post("slide", {"title": alt, "status": "published", "sort": sort, "slug": slug,
                                                "focus": focus, "note": NOTE, "link": LINK, "pages": pages,
                                                "start_date": start.isoformat()})
                if dry:
                    print("（試算）輪播", key, clean["extra"], clean.get("start_date"))
                    continue
                pid = wa.save_post(cur, clean, "claude")
                name = wa.save_image(MEDIA, (PICKS / f"{key}.png").read_bytes(), thumb=True, max_edge=wa.SLIDE_MAX_EDGE)
                cur.execute(f"UPDATE {wa.TABLE} SET cover=%s, updated_by=%s, extra={wa.UPLOAD_COVER_KEYS} WHERE id=%s",
                            (name, "claude", datetime.now().strftime("%Y-%m-%d %H:%M"), pid))
                print("輪播上傳", pid, key, name)
            # 2. 粉專草稿（不勾選）
            site = fb_drafts.site_url(cur)
            for n, key, topic, body in FB_PLAN:
                day = weekdays(start, n)
                tk = f"promo-practice-{key}"
                cur.execute("SELECT id FROM fb_post_drafts WHERE topic_key=%s AND status<>'discarded'", (tk,))
                if cur.fetchone():
                    print("粉專草稿已經有了", tk)
                    continue
                msg = fb_drafts.add_footer(with_ai(body), site)
                errors, warns = fb_drafts.check(msg)
                assert not errors, (key, errors)
                if dry:
                    print("（試算）粉專", day, key, topic, "提醒：", warns)
                    continue
                card = wa.save_image(MEDIA, (PROMO / f"fb_{key}.jpg").read_bytes())
                photo = wa.save_image(MEDIA, (PICKS / f"{key}.png").read_bytes())
                cur.execute("INSERT INTO fb_post_drafts (day, category, topic_key, topic, brief, link, message, seo, web_sync, "
                            "image, image_meta, card, card_meta, picked, meta, created_by) "
                            "VALUES (%s,'own',%s,%s,%s,%s,%s,'{}',0,%s,%s,%s,%s,0,%s,'claude')",
                            (day, tk, topic, "每日聽練集點活動（11-19 john）", PRACTICE, msg, photo,
                             json.dumps({"src": "studio", "note": "每日聽練集點宣傳照"}, ensure_ascii=False), card,
                             json.dumps({"src": "compose_promo"}, ensure_ascii=False), "宣傳：每日聽練集點"))
                print("粉專草稿", cur.lastrowid, day, key, topic, "提醒：", warns)
            # 2b. 多圖貼文（第二套 6 張，左右滑動）
            n, topic, body, files = ALBUM
            day = weekdays(start, n)
            tk = "promo-practice-album"
            cur.execute("SELECT id FROM fb_post_drafts WHERE topic_key=%s AND status<>'discarded'", (tk,))
            if cur.fetchone():
                print("粉專多圖草稿已經有了", tk)
            else:
                msg = fb_drafts.add_footer(with_ai(body), site)
                errors, warns = fb_drafts.check(msg)
                assert not errors, ("album", errors)
                if dry:
                    print("（試算）粉專多圖", day, topic, len(files), "張", "提醒：", warns)
                else:
                    names = [wa.save_image(MEDIA, (PROMO / f).read_bytes()) for f in files]
                    cur.execute("INSERT INTO fb_post_drafts (day, category, topic_key, topic, brief, link, message, seo, web_sync, "
                                "image, image_meta, card, card_meta, picked, meta, created_by) "
                                "VALUES (%s,'own',%s,%s,%s,%s,%s,'{}',0,%s,%s,%s,%s,0,%s,'claude')",
                                (day, tk, topic, "每日聽練集點活動（11-22 john：5 則照排＋1 則多圖）", PRACTICE, msg, names[0],
                                 json.dumps({"src": "studio", "note": "每日聽練集點第二套方形圖"}, ensure_ascii=False), names[0],
                                 json.dumps({"src": "promo_set2", "album": names}, ensure_ascii=False), "宣傳：每日聽練集點（多圖）"))
                    print("粉專多圖草稿", cur.lastrowid, day, topic, len(names), "張", "提醒：", warns)
            # 3. LINE（手動群發）
            out = PROMO / "line"
            for n, key, text in LINE_PLAN:
                day = weekdays(start, n)
                print(("（試算）" if dry else "") + "LINE", day, key)
                if not dry:
                    out.mkdir(parents=True, exist_ok=True)
                    shutil.copy(PROMO / f"line_{key}.jpg", out / f"{day}_line_{key}.jpg")
                    (out / f"{day}_line_{key}.txt").write_text(text.rstrip() + "\n" + AI_NOTE + "\n", encoding="utf-8")
        if dry:
            con.rollback()
        else:
            con.commit()
    finally:
        con.close()


if __name__ == "__main__":
    main()
