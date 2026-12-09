"""每日衛教影片自動發粉專＋YouTube（11-28 john：做好的衛教影片「同一天晚上自動發」、「同時推送 youtube」）。
平日 10:30 knowledge-daily 做好、QA 過的影片（/mnt/hdd/studio/final/knowledge/<日期>_<草稿id>_<題目>.mp4），
19:30 由 knowledge-post.timer 發出去，跟 10:30 的同題圖文貼文錯開。
- 粉專：照 post_knowledge_fb_1124.py：fb_page.publish_video 原生影片（Facebook 會當成 Reels）、封面＝第 1 幀標題頁、
  文末「（圖片由 AI 生成）」（店長、m01 是 H3 畫的）、記到 fb_posts（created_by claude）。
- YouTube：門市頻道 @rosund（y1crm config [youtube] 的授權），公開、非兒童、允許嵌入、勾「含 AI 合成內容」
  （containsSyntheticMedia：店長畫面是 H3、聲音是仿聲），封面＝第 1 幀。說明欄沿用 y1crm video_youtube 的門市資料、官網連結、衛教聲明。
  上傳前先確認授權的是門市頻道（11-08 曾選錯成 john 個人頻道）。
  ⚠ y1crm 文件寫「API 稽核前程式上傳會被鎖私人」是舊規定：Google 2026-11-02 已取消（videos.insert 文件、Revision History），
  預設額度每天 100 次 videos.insert。
文字只用 slides.json 裡 QA 過的內容（店長大綱＋每頁標題和重點）。

不發、改通知 john 的情況：
- 文字檢查（fb_page.check_post_text＋fb_drafts.check）有錯誤，或有療效／促銷／品牌提醒（只放過「耳機」那條，耳機題本來就會寫到）。
- 影片用到的店長素材不是 11-24 發文前放大檢查過（沒有痣）的那幾個檔（雜湊對不上）→ 先放大檢查再發。
發過的記在 posted_fb.json（每支記 fb_id、yt_id），不會重發；"skip" 的永遠不發（#34、#41 是 11-23 前的舊格式）；
"yt_skip" 的不傳 YouTube（11-28 前發過粉專的 6 支，john：舊的不補）。

12-02 john：「以後標準版和 shorts 都出，shorts 可以精簡。facebook 的 reel 也同步推送」→ 每支再發直式短版
（make_short.py 做的 final/knowledge/shorts/<日期>_<id>_<題目>_short.mp4，QA 過才有檔）：
- reel：粉專 Reels（video_reels 三段式上傳：start → rupload 傳檔 → finish PUBLISHED），記 reel_id。
- yts：YouTube Shorts（直式、90 秒內，YouTube 自動當 Shorts；標題加 #Shorts、說明欄附完整版連結），記 yts_id。
順序：粉專影片 → YouTube 標準版 → 粉專 Reels → YouTube Shorts。短版沒做好不擋標準版，只通知。

用法（y1crm venv）：/home/john/y1crm/venv/bin/python post_knowledge_daily.py [--date 2026-11-25] [--only fb|yt] [--dry]"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, "/home/john/y1crm")
sys.path.insert(0, "/home/john/y1crm/scripts/ops")
import pymysql  # noqa: E402

import config  # noqa: E402
from api import fb_drafts, fb_page, youtube  # noqa: E402
from api import video_youtube as vy  # noqa: E402
from notify import send  # noqa: E402

YOUTUBE_AUTO = True           # 11-28 john「每天自動，舊的不補」：19:30 粉專和 YouTube 一起發；舊的 6 支記 yt_skip
FINAL = Path("/mnt/hdd/studio/final/knowledge")
SHORTS = FINAL / "shorts"                 # 12-02：直式短版（make_short.py）
PLATFORMS = ("fb", "yt", "reel", "yts")   # 粉專影片、YouTube 標準版、粉專 Reels、YouTube Shorts
WORK = Path("/mnt/hdd/studio/knowledge")
LEDGER = WORK / "posted_fb.json"
FF = "/home/john/studio/venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
SHOP_TAG = "#睿聲助聽器中正店"
# 發文前放大看過、沒有痣的店長素材（換了檔就要重新檢查，見 heal_spots_1124.py）。
# 11-28 john「依照建議選用」：intro／outro／mgr_counter 換成 FLUX.3 店長 a 組（臉放大原尺寸看過無痣斑細紋）；mgr_reception 仍是 11-24 檢查過的
APPROVED = {
    "/home/john/studio/knowledge/assets/presenter/intro.mp4": "3ab62fe68164477ca072a301cc0b20972ce321be",
    "/home/john/studio/knowledge/assets/presenter/outro.mp4": "23ee4016ad2de6a9d469778dd486d8db491d09b0",
    "/home/john/studio/knowledge/assets/brand/mgr_counter.png": "b3534a54c0f8055a7384c999ed2c6e7c6afbf658",
    "/home/john/studio/knowledge/assets/brand/mgr_reception.png": "6da44588a8533b969a37460f241b73e8b5d1f9c2",
}
OK_WARN = ("寫到「耳機」",)
TITLE = {"45": "耳鳴先找耳鼻喉科醫師檢查原因"}      # 草稿題目不適合當標題的（跟 11-24 粉專用的一樣）
AI_NOTE = "影片中的人物畫面與配音由 AI 生成。"
TAIL = """

聽力或助聽器上有什麼想問的，歡迎來電或到門市跟我們聊聊 😊

—— 韻譯助聽器・官網 ——
🎧 每日聽練（每天幾分鐘的聽聲音練習）：https://y1ear.com/practice/
👂 線上聽力測驗（在家先做自我檢測）：https://y1ear.com/hearing-test
📅 線上預約到門市：https://y1ear.com/booking

{tags}

（圖片由 AI 生成）"""
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"


def sha1(p):
    return hashlib.sha1(Path(p).read_bytes()).hexdigest()


def first_frame(mp4):
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "f0.jpg"
        subprocess.run([FF, "-v", "error", "-y", "-i", str(mp4), "-frames:v", "1", "-q:v", "2", str(out)], check=True)
        return out.read_bytes()


def manager_problems(work):
    """影片裡用到的店長素材都要是檢查過的那幾個檔。"""
    bad = []
    for m in json.load(open(work / "manifest.json")):
        src = str(m.get("source") or "")
        if m.get("kind") in ("mgr", "mgr_video") or "/presenter/" in src or "mgr" in Path(src).name:
            if src not in APPROVED:
                bad.append(f"沒檢查過的店長素材 {src}")
            elif sha1(src) != APPROVED[src]:
                bad.append(f"店長素材換過檔 {src}")
    return bad


def parts(did, sp):
    """(題目, 店長大綱, 重點條列, 草稿 hashtag)：都是 slides.json 裡 QA 過的內容。"""
    post = sp.get("post") or {}
    topic = TITLE.get(did) or post.get("topic") or sp["slides"][0]["title"]
    intro = (sp.get("intro") or "").strip() or f"驗配師用一分鐘跟大家聊聊「{topic}」。"
    slides = sp["slides"]
    content = slides[1:-1] if len(slides) >= 3 else slides[1:]
    pts = []
    for s in content[:4]:
        b = [x.strip() for x in s.get("bullets") or [] if x.strip()]
        sep = " " if s["title"][-1:] in "？！?!" else "："          # 「覺得別人講話變小聲？」後面不再接冒號
        pts.append(f"・{s['title']}{sep}{'、'.join(b)}" if b else f"・{s['title']}")
    tags = []
    for t in [SHOP_TAG] + re.findall(r"#[^\s#]+", post.get("message") or ""):
        if t not in tags:
            tags.append(t)
    return topic, intro, pts, tags


def build_text(did, sp):
    topic, intro, pts, tags = parts(did, sp)
    body = f"{topic} 👂\n\n{intro}\n\n" + "\n".join(pts)
    return topic, body + TAIL.format(tags=" ".join(tags[:5]))


def yt_meta(did, sp, store, site):
    """YouTube 的 snippet＋status。格式照 y1crm video_youtube.pack()（CRM「影片送 YouTube」用的）。"""
    topic, intro, pts, tags = parts(did, sp)
    site = (site or "").rstrip("/")
    brand = store.get("brand") or store.get("name") or ""
    title = vy._plain(f"{topic}｜聽力小知識")
    if brand and len(f"{title}｜{brand}") <= vy.TITLE_MAX:
        title = f"{title}｜{brand}"
    blocks = ["\n".join([vy._plain(intro), *(vy._plain(p) for p in pts)]), "\n".join(vy._links(site)),
              "\n".join(vy.store_lines(store, site)), vy.DISCLAIMER, AI_NOTE, vy._hashtags(["聽力小知識"])]
    desc = "\n\n".join(b for b in blocks if b)[:vy.DESC_MAX]
    yt_tags = []
    for t in [*(x.lstrip("#") for x in tags[1:]), "聽力小知識", *vy.BASE_TAGS, brand, vy._tag(store.get("name") or "")]:
        t = re.sub(r"[<>,]", "", str(t)).strip()
        if t and t not in yt_tags and len(",".join(yt_tags + [t])) <= vy.TAGS_MAX:
            yt_tags.append(t)
    return {"snippet": {"title": title[:vy.TITLE_MAX], "description": desc, "tags": yt_tags, "categoryId": "27",
                        "defaultLanguage": "zh-Hant", "defaultAudioLanguage": "zh-Hant"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "embeddable": True,
                       "license": "youtube", "containsSyntheticMedia": True}}


def _yt_open(req, timeout):
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.headers, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise youtube.YouTubeError(youtube._err(e)) from None
    except urllib.error.URLError as e:
        raise youtube.YouTubeError(f"連不上 Google：{e.reason}") from None


def yt_upload(mp4, meta, thumb):
    """可續傳上傳（一次送完）→ (影片 id, 提醒)。封面設定失敗不算失敗，只回提醒。"""
    ch = youtube.my_channel()
    if not ch or ch.get("id") != config.YOUTUBE.get("channel_id"):
        raise youtube.YouTubeError(f"授權的不是門市頻道（{(ch or {}).get('title')}），沒有上傳")
    data = mp4.read_bytes()
    auth = {"Authorization": f"Bearer {youtube.access_token()}"}
    hdr, _ = _yt_open(urllib.request.Request(
        f"{UPLOAD}/videos?uploadType=resumable&part=snippet,status", method="POST",
        data=json.dumps(meta, ensure_ascii=False).encode(),
        headers={**auth, "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(data))}), 60)
    _, v = _yt_open(urllib.request.Request(hdr["Location"], method="PUT", data=data,
                                           headers={**auth, "Content-Type": "video/mp4"}), 900)
    vid, note = v.get("id"), []
    if not vid:
        raise youtube.YouTubeError(f"上傳沒有回影片 id：{json.dumps(v, ensure_ascii=False)[:200]}")
    st = v.get("status") or {}
    if st.get("privacyStatus") != "public":
        note.append(f"YouTube 回的權限是 {st.get('privacyStatus')}，不是公開")
    if thumb:                                       # Shorts 不設封面（YouTube 用直式畫面自己挑）
        try:
            _yt_open(urllib.request.Request(f"{UPLOAD}/thumbnails/set?videoId={vid}", method="POST", data=thumb,
                                            headers={**auth, "Content-Type": "image/jpeg"}), 120)
        except youtube.YouTubeError as e:
            note.append(f"封面沒設成（{e}），YouTube 會自己挑一格")
    # 11-28 第一次上傳：videos.list 讀不到 containsSyntheticMedia（上傳時有帶）→ 上傳後再用 videos.update 明寫一次
    #   （update 的回應會帶 true；list 仍不顯示，要到 YouTube 工作室「變造或合成內容」看）
    try:
        r = youtube.put("videos", {"part": "status"}, {"id": vid, "status": {**meta["status"], "publicStatsViewable": True}})
        if (r.get("status") or {}).get("containsSyntheticMedia") is not True:
            note.append("AI 合成標示沒設成，請到 YouTube 工作室勾選")
    except youtube.YouTubeError as e:
        note.append(f"AI 合成標示沒設成（{e}），請到 YouTube 工作室勾選")
    return vid, note


def reel_text(did, sp):
    """粉專 Reels 的說明：比影片貼文短（題目＋店長大綱），官網區塊和 AI 字樣照舊。"""
    topic, intro, _, tags = parts(did, sp)
    return f"{topic} 👂\n\n{intro}" + TAIL.format(tags=" ".join(tags[:5]))


def yts_meta(did, sp, store, site, full_id):
    """YouTube Shorts：標題加 #Shorts、說明欄最前面附完整版連結，其餘同標準版。"""
    meta = yt_meta(did, sp, store, site)
    topic = parts(did, sp)[0]
    meta["snippet"]["title"] = vy._plain(f"{topic}｜聽力小知識 #Shorts")[:vy.TITLE_MAX]
    desc = meta["snippet"]["description"]
    if full_id:
        desc = f"完整版：https://youtu.be/{full_id}\n\n" + desc
    meta["snippet"]["description"] = (desc + " #Shorts")[:vy.DESC_MAX]
    return meta


def fb_reel(mp4, desc):
    """粉專 Reels：start → rupload 傳檔 → finish（PUBLISHED）。回影片 id；開發模式回 None。"""
    if fb_page.dev_mode():
        print("[FB 開發模式，Reels 沒有真發]")
        return None
    page = fb_page._cfg("page_id") or "me"
    tok = fb_page._page_token()
    r = fb_page._call(tok, f"{page}/video_reels", {"upload_phase": "start"}, "POST", timeout=60)
    vid = r.get("video_id")
    if not vid:
        raise fb_page.GraphError(f"Reels 開始上傳沒有回影片 id：{json.dumps(r, ensure_ascii=False)[:200]}")
    ver = fb_page._cfg("graph_version") or "v24.0"
    url = r.get("upload_url") or f"https://rupload.facebook.com/video-upload/{ver}/{vid}"
    data = mp4.read_bytes()
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(data)),
        "Content-Type": "application/octet-stream"})
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            up = json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise fb_page.GraphError(f"Reels 傳檔失敗：HTTP {e.code} {e.read()[:300]!r}") from None
    except urllib.error.URLError as e:
        raise fb_page.GraphError(f"Reels 傳檔連不上：{e.reason}") from None
    if not up.get("success"):
        raise fb_page.GraphError(f"Reels 傳檔沒成功：{json.dumps(up, ensure_ascii=False)[:200]}")
    f = fb_page._call(tok, f"{page}/video_reels", {"upload_phase": "finish", "video_id": vid,
                                                    "video_state": "PUBLISHED", "description": desc}, "POST", timeout=120)
    if not f.get("success"):
        raise fb_page.GraphError(f"Reels 發佈沒成功：{json.dumps(f, ensure_ascii=False)[:200]}")
    return vid


def log_fb(vid, msg, status, err):
    con = pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor, autocommit=True)
    try:
        with con.cursor() as cur:
            cur.execute("INSERT INTO fb_posts (web_post_id, fb_post_id, message, link, status, error, created_by) "
                        "VALUES (NULL,%s,%s,'',%s,%s,'claude')", (vid, msg, status, err and err[:255]))
    finally:
        con.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--only", choices=list(PLATFORMS))
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    want = {a.only} if a.only else ({"fb", "yt", "reel", "yts"} if YOUTUBE_AUTO else {"fb", "reel"})
    ledger = json.load(open(LEDGER)) if LEDGER.exists() else {}
    vids = sorted(FINAL.glob(f"{a.date}_*.mp4"))
    if not vids:
        print(f"{a.date} 沒有做好的衛教影片，不用發")
        return
    store = site = None
    for mp4 in vids:
        m = re.match(r"^(\d{4}-\d{2}-\d{2})_(\d+)_", mp4.name)
        if not m:
            continue
        did = m.group(2)
        ent = ledger.setdefault(did, {})
        todo = [p for p in PLATFORMS if p in want and not ent.get(f"{p}_id") and not ent.get(f"{p}_skip")]
        if ent.get("skip") or not todo:
            print(f"#{did} 跳過（{ent.get('skip') or '都發過了'}）")
            continue
        work = WORK / f"{m.group(1)}_{did}"
        sp = json.load(open(work / "slides.json"))
        topic, msg = build_text(did, sp)
        e1, w1 = fb_page.check_post_text(msg)
        e2, w2 = fb_drafts.check(msg)
        errs = e1 + e2
        warns = [w for w in dict.fromkeys(w1 + w2) if not w.startswith(OK_WARN)]
        mgr = manager_problems(work)
        short = next(iter(sorted(SHORTS.glob(f"{m.group(1)}_{did}_*_short.mp4"))), None)
        no_short = []
        if short is None and any(p in todo for p in ("reel", "yts")):
            no_short = [p for p in todo if p in ("reel", "yts")]
            todo = [p for p in todo if p not in no_short]
        print(f"#{did}《{topic}》{mp4.name} 要發 {todo}（短版 {short.name if short else '沒有'}）\n"
              f"錯誤 {errs} 提醒 {warns} 店長素材 {mgr or '都檢查過'}")
        if "fb" in todo:
            print(f"\n【粉專】\n{msg}\n")
        rmsg = None
        if "reel" in todo:
            rmsg = reel_text(did, sp)
            e4, w4 = fb_page.check_post_text(rmsg)
            e5, w5 = fb_drafts.check(rmsg)
            errs += e4 + e5
            warns += [w for w in dict.fromkeys(w4 + w5) if not w.startswith(OK_WARN) and w not in warns]
            print(f"【粉專 Reels】{short.name}\n{rmsg}\n")
        meta = None
        if "yt" in todo or "yts" in todo:
            if store is None:
                con = pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor)
                try:
                    with con.cursor() as cur:
                        store, site = fb_drafts.store_info(cur), fb_drafts.site_url(cur)
                finally:
                    con.close()
            meta = yt_meta(did, sp, store, site)
            e3, _ = fb_page.check_post_text(meta["snippet"]["description"])
            errs += e3
            print(f"【YouTube】{meta['snippet']['title']}\n標籤 {meta['snippet']['tags']}\n{meta['status']}\n\n"
                  f"{meta['snippet']['description']}\n")
            if "yts" in todo:
                sm = yts_meta(did, sp, store, site, ent.get("yt_id") or "（完整版 id）")
                print(f"【YouTube Shorts】{short.name}\n{sm['snippet']['title']}\n\n{sm['snippet']['description'][:300]}…\n")
        if no_short:
            print(f"短版沒做好，{no_short} 這次不發")
            if not a.dry:
                send(f"🎬 衛教影片 #{did}《{topic}》沒有直式短版（make_short.py 沒做成或 QA 沒過），"
                     f"Reels／Shorts 這次沒發；標準版照常。")
        if not todo:
            continue
        if errs or warns or mgr:
            why = "；".join(errs + warns + mgr)
            print("有問題，沒發：" + why)
            if not a.dry:
                send(f"🎬 衛教影片 #{did}《{topic}》沒有自動發：{why}\n影片：{mp4}")
            continue
        if a.dry:
            print("（試算）沒發")
            continue
        thumb = first_frame(mp4)
        done, fail = [], []
        if "fb" in todo:
            try:
                vid = fb_page.publish_video(msg, topic, mp4.read_bytes(), thumb)
                status, err = ("sent" if vid else "dev"), None
            except fb_page.GraphError as e:
                vid, status, err = None, "failed", str(e)
            log_fb(vid, msg, status, err)
            print(f"#{did} 粉專：{status} {vid or err}")
            if status == "sent":
                ent.update(fb_id=vid, at=datetime.now().strftime("%Y-%m-%d %H:%M"), file=mp4.name)
                done.append(f"粉專 https://www.facebook.com/reel/{vid}/")
            else:
                fail.append("粉專是開發模式，沒有真的發" if status == "dev" else f"粉專失敗：{err}")
        if "yt" in todo:
            try:
                yid, note = yt_upload(mp4, meta, thumb)
                ent.update(yt_id=yid, yt_at=datetime.now().strftime("%Y-%m-%d %H:%M"), file=mp4.name)
                done.append(f"YouTube https://youtu.be/{yid}" + (f"（{'；'.join(note)}）" if note else ""))
                print(f"#{did} YouTube：{yid} {note}")
            except youtube.YouTubeError as e:
                fail.append(f"YouTube 失敗：{e}")
                print(f"#{did} YouTube 失敗：{e}")
            json.dump(ledger, open(LEDGER, "w"), ensure_ascii=False, indent=1)
        if "reel" in todo:
            try:
                vid = fb_reel(short, rmsg)
                status, err = ("sent" if vid else "dev"), None
            except fb_page.GraphError as e:
                vid, status, err = None, "failed", str(e)
            log_fb(vid, rmsg, status, err)
            print(f"#{did} 粉專 Reels：{status} {vid or err}")
            if status == "sent":
                ent.update(reel_id=vid, reel_at=datetime.now().strftime("%Y-%m-%d %H:%M"), short_file=short.name)
                done.append(f"粉專 Reels https://www.facebook.com/reel/{vid}/")
            else:
                fail.append("粉專是開發模式，Reels 沒有真的發" if status == "dev" else f"粉專 Reels 失敗：{err}")
            json.dump(ledger, open(LEDGER, "w"), ensure_ascii=False, indent=1)
        if "yts" in todo:
            try:
                sm = yts_meta(did, sp, store, site, ent.get("yt_id"))
                yid, note = yt_upload(short, sm, None)
                ent.update(yts_id=yid, yts_at=datetime.now().strftime("%Y-%m-%d %H:%M"), short_file=short.name)
                done.append(f"YouTube Shorts https://youtube.com/shorts/{yid}" + (f"（{'；'.join(note)}）" if note else ""))
                print(f"#{did} YouTube Shorts：{yid} {note}")
            except youtube.YouTubeError as e:
                fail.append(f"YouTube Shorts 失敗：{e}")
                print(f"#{did} YouTube Shorts 失敗：{e}")
        json.dump(ledger, open(LEDGER, "w"), ensure_ascii=False, indent=1)
        send(f"🎬 衛教影片 #{did}《{topic}》\n" + "\n".join(["✅ " + x for x in done] + ["❌ " + x for x in fail]))
        if fail:
            sys.exit(1)


if __name__ == "__main__":
    main()
