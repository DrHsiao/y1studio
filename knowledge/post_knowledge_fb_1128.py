"""11-28 john 問「#61《高溫是助聽器的敵人》沒有看到推送」：每日自動流程只做影片＋Telegram 通知、不發粉專，
#61 影片 11-25 做好後一直沒發（同題的圖文貼文 11-25 10:30 已自動發）。沿用 post_knowledge_fb_1124.py 的發法，只發 #61。
用法（y1crm venv）：/home/john/y1crm/venv/bin/python post_knowledge_fb_1128.py [--dry]"""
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
    ("61", "高溫是助聽器的敵人",
     "車內儀表板、吹風機旁、烘碗機旁，這些地方都可能讓助聽器「熱壞」🌡️\n\n驗配師用一分鐘跟大家聊聊，助聽器怕熱要怎麼收、平常怎麼保養。\n\n"
     "・助聽器的零件怕高溫，別放在車內儀表板、吹風機或烘碗機旁邊\n・收在乾燥盒裡，放在陰涼、穩定的地方\n・每天用乾布擦一擦，睡前打開電池門、放進乾燥盒除濕",
     "#睿聲助聽器中正店 #助聽器保養 #高溫注意 #助聽器"),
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
