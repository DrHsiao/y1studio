"""11-24 23:0x john：衛教影片「5 支今晚一起發粉專」（#44 #45 #47 #50 #58，新順序：店長開頭＋大綱 → AI 內容 → 店長結尾）。
用 y1crm 的 fb_page.publish_video（原生影片，不貼 YouTube），文字過 fb_page.check_post_text＋fb_drafts.check（有錯就不發），
封面＝影片第 1 幀（標題頁）。每則文末「（圖片由 AI 生成）」（影片裡的店長是 H3 畫的，授權規定公開要標示）。
發完記到 fb_posts（web_post_id 空、created_by claude）。順序：舊題先發，#58 最後（粉專最上面）。
用法（y1crm venv）：/home/john/y1crm/venv/bin/python post_knowledge_fb_1124.py [--dry]"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/home/john/y1crm")
import pymysql  # noqa: E402

import config  # noqa: E402
from api import fb_drafts, fb_page  # noqa: E402

FINAL = Path("/mnt/hdd/studio/final/knowledge")
FF = "/home/john/studio/venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
TAIL = """

聽力或助聽器上有什麼想問的，歡迎來電或到門市跟我們聊聊 😊

—— 韻譯助聽器・官網 ——
🎧 每日聽練（每天幾分鐘的聽聲音練習）：https://y1ear.com/practice/
👂 線上聽力測驗（在家先做自我檢測）：https://y1ear.com/hearing-test
📅 線上預約到門市：https://y1ear.com/booking

{tags}

（圖片由 AI 生成）"""
POSTS = [
    ("44", "為什麼「聽得到、聽不清楚」",
     "「四」跟「十」、「吃」跟「七」老是聽錯？👂\n\n驗配師用一分鐘跟大家聊聊，為什麼會「聽得到、卻聽不清楚」，發現了又可以先做什麼。\n\n"
     "・不是沒聽到，是高頻的聲音先變弱了\n・先到耳鼻喉科請醫師評估，排除中耳或其他原因\n・確認聽力狀況後，再請聽力專業人員評估是否需要助聽器",
     "#睿聲助聽器中正店 #聽不清楚 #高頻聽力 #助聽器"),
    ("45", "耳鳴先找耳鼻喉科醫師檢查原因",
     "半夜耳朵嗡嗡響，先別急著找偏方 🙅\n\n驗配師跟大家聊聊，遇到耳鳴的時候應該先怎麼做。\n\n"
     "・耳鳴的原因很多，別自己亂買偏方，也別亂滴東西進耳朵\n・先找耳鼻喉科醫師檢查，確認原因再處理\n・如果跟聽力退化有關，再請聽力專業人員評估",
     "#睿聲助聽器中正店 #耳鳴 #耳鼻喉科 #聽力"),
    ("47", "充電式助聽器的充電",
     "充電式助聽器，左右耳老是搞混？🔋\n\n驗配師分享一個簡單的小秘訣，還有每天晚上的充電習慣。\n\n"
     "・紅色＝右耳、藍色＝左耳，放進充電座前先看一眼\n・每晚取下用乾布擦乾淨，對好位置放回充電座\n・隔天早上取出直接戴上就好\n\n指示燈怎麼看、出門旅行要帶什麼，也都可以來門市問我們。",
     "#睿聲助聽器中正店 #充電式助聽器 #助聽器保養 #助聽器"),
    ("50", "戴耳機的音量習慣",
     "戴耳機追劇、聽音樂，音量要抓多少才好？🎧\n\n驗配師跟大家聊聊，音量怎麼抓、聽多久要休息，耳朵才不會累壞。\n\n"
     "・音量控制在六成以內，聽得舒服就好\n・連續聽大約一小時，就摘下耳機讓耳朵休息\n・覺得別人講話變小聲、電視越開越大聲，先找耳鼻喉科醫師或聽力專業人員評估",
     "#睿聲助聽器中正店 #耳機音量 #聽力保健 #護耳"),
    ("58", "長輩不想戴助聽器的心情",
     "家裡長輩不太想戴助聽器，他心裡其實在想什麼？💬\n\n驗配師跟大家聊聊，家人可以怎麼陪伴。\n\n"
     "・長輩不是不想聽，是聽不太到，又不想被當成「壞掉了」\n・比起講道理，試著說「我們一起去給醫師看看聽力好不好？」\n・多一點耐心，願意戴助聽器是一個慢慢來的過程",
     "#睿聲助聽器中正店 #家人溝通 #長輩聽力 #助聽器"),
]


def video(did):
    f = sorted(FINAL.glob(f"2026-11-*_{did}_*.mp4"))
    assert len(f) == 1, (did, f)
    return f[0]


def first_frame(mp4):
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "f0.jpg"
        subprocess.run([FF, "-v", "error", "-y", "-i", str(mp4), "-frames:v", "1", "-q:v", "2", str(out)], check=True)
        return out.read_bytes()


def main():
    dry = "--dry" in sys.argv
    bad = False
    for did, title, body, tags in POSTS:
        msg = body + TAIL.format(tags=tags)
        e1, w1 = fb_page.check_post_text(msg)
        e2, w2 = fb_drafts.check(msg)
        print(f"#{did} {video(did).name} 錯誤 {e1 + e2} 提醒 {w1 + w2}")
        bad |= bool(e1 or e2)
        if dry:
            print(msg, "\n")
    if bad or dry:
        print("有錯誤，沒發" if bad else "（試算）沒發")
        return
    con = pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor, autocommit=True)
    try:
        for did, title, body, tags in POSTS:
            msg = body + TAIL.format(tags=tags)
            mp4 = video(did)
            try:
                vid = fb_page.publish_video(msg, title, mp4.read_bytes(), first_frame(mp4))
                status, err = ("sent" if vid else "dev"), None
            except fb_page.GraphError as e:
                vid, status, err = None, "failed", str(e)
            with con.cursor() as cur:
                cur.execute("INSERT INTO fb_posts (web_post_id, fb_post_id, message, link, status, error, created_by) "
                            "VALUES (NULL,%s,%s,'',%s,%s,'claude')", (vid, msg, status, err and err[:255]))
            print(f"#{did} {title}：{status} {vid or err}")
            if status == "failed":
                print("失敗就停，後面的先不發")
                return
    finally:
        con.close()


if __name__ == "__main__":
    main()
