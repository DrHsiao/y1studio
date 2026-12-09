"""每日聽力知識影片：投影片＋字幕＋專業配音（2026-11-14 john：「每日的聽力知識影片就改用投影片和字幕＋專業人員的配音效果處理，應該比較省算力」）。
全程不用顯卡：草稿唯讀取自 y1crm（john 同意，只讀不寫）→ Flash-Next 改寫成投影片稿（think high、num_ctx 8192）
→ Qwen3-TTS 用 CPU 逐句配音 → PIL 畫投影片 → compose_film.py 合成（字幕、片尾）。

用法：python3 make_knowledge_video.py --draft-id 34      （或 --today 自動挑今天一則）
輸出：/mnt/hdd/studio/knowledge/<日期>_<草稿id>/knowledge.mp4（＋slides.json、投影片 PNG、配音 wav）
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = "/home/john/studio/knowledge"
OUT = "/mnt/hdd/studio/knowledge"
Y1 = "/home/john/y1crm"
LLM = "http://127.0.0.1:11436/api/chat"
MODEL = "qwen3.8-flash-next:125b-a6b-q4_K_M"
BANNED = ["鬼", "療效", "改善聽力", "保證", "最好", "第一", "唯一", "免費", "優惠", "折扣", "價格", "贈品", "抽獎",
          "預防失智", "延緩", "治好", "恢復聽力", "聽得清楚", "立刻聽"]
PREFER = ["care", "health", "family", "tool", "web"]      # 挑題順序：保養、健康、家庭…（新聞不做）


def fetch(draft_id=None):
    """唯讀：SET SESSION TRANSACTION READ ONLY 後只做 SELECT。"""
    code = f"""
import sys, json; sys.path.insert(0, {Y1!r})
import config, pymysql
c = pymysql.connect(**config.db_params(), cursorclass=pymysql.cursors.DictCursor)
cur = c.cursor(); cur.execute("SET SESSION TRANSACTION READ ONLY")
if {draft_id!r}:
    cur.execute("SELECT id, day, category, topic, message FROM fb_post_drafts WHERE id=%s", ({draft_id!r},))
else:
    cur.execute("SELECT id, day, category, topic, message FROM fb_post_drafts WHERE day=CURDATE() AND status<>'discarded'")
rows = cur.fetchall(); c.close()
print(json.dumps(rows, ensure_ascii=False, default=str))
"""
    rows = json.loads(subprocess.run([f"{Y1}/venv/bin/python", "-c", code], capture_output=True, text=True, check=True).stdout)
    if not rows:
        sys.exit("找不到草稿")
    rows.sort(key=lambda r: PREFER.index(r["category"]) if r["category"] in PREFER else 99)
    r = rows[0]
    if r["category"] not in PREFER:
        sys.exit(f"今天沒有適合做知識影片的草稿（只有 {r['category']}）")
    # 去掉官網連結區塊、hashtag、表情符號
    # 12-02：只切「一行開頭的 ——」（官網連結區塊）。原本 split("——") 會把正文裡的破折號也當成切點，
    #   12-01 #83「別漏掉——寶寶出生後…」只剩兩句 → 模型寫不出 5～6 頁，三次都不合格、當天沒影片。
    msg = re.split(r"(?m)^\s*——", r["message"])[0]
    msg = re.sub(r"#\S+", "", msg)
    msg = re.sub(r"[\U0001F300-\U0001FAFF☀-➿️]", "", msg).strip()
    r["clean"] = msg
    return r


PROMPT = """你是台灣助聽器門市的衛教編輯。把下面這篇粉專貼文改寫成 60～90 秒的「聽力小知識」投影片影片稿。
規則：
1. 只能用貼文裡有的內容，不可以新增任何做法、數字、研究或說法。
2. 繁體中文、台灣用語，口吻像驗配師親切地跟長輩說明。不要表情符號、不要網址、不要 hashtag。
3. 助聽器是醫療器材：不寫療效或保證、不用「最好、第一、唯一、保證」、不提價格與品牌。
   這些詞一個都不要出現：<<BANNED>>。
   不要用「鬼」字（客群是長輩，會聯想到死亡；連「搞鬼」「膽小鬼」「鬼門關」都不要）。
   「第一」兩個字完全不要出現：連「第一個」「第一步」「第一次」這種順序說法也不要用，改說「首先」「再來」「還有」或直接講。
4. 共 5～6 頁：第 1 頁是標題頁；中間每頁一個重點；最後一頁是溫和的邀請（聽力或助聽器有問題歡迎來電或到門市聊聊）。
5. 每頁：title（14 字內）、bullets（0～3 條，每條 16 字內，標題頁可以空）、narration（這頁要念的旁白，1～3 句，口語）。
6. 全部 narration 加起來 150～260 字。
7. intro：影片一開始店長打完招呼（「大家好，我是睿聲中正門市的驗配師」已經說了）之後，接著用聊天的口吻告訴大家這支影片要聊什麼（大綱）。
   1～2 句、35～70 字，像在門市跟熟客說話，可以用「喔、啦、呢」；不要再說大家好、不要自我介紹、不要照念標題、不要條列口氣。
只輸出 JSON：{"intro":"","slides":[{"title":"","bullets":[],"narration":""}, ...]}

【貼文】
"""
PROMPT = PROMPT.replace("<<BANNED>>", "、".join(f"「{w}」" for w in BANNED))   # 12-02：把程式會擋的詞全部先告訴模型（12-01 第 3 次栽在「聽得清楚」）


def write_slides(post):
    body = {"model": MODEL, "stream": False, "think": "high",
            "messages": [{"role": "user", "content": PROMPT + post["clean"]}],
            # 11-28：高度思考的思考字數也算在 num_predict 裡；4000 時思考常用掉 3000 以上，JSON 寫到一半被截斷＝「格式不對」
            #   （11-24 #59、11-28 #32 #73 #75）。num_ctx 維持 8192（共用 ollama，改了會重新載入），輸出上限拉到 6500。
            "options": {"num_ctx": 8192, "num_predict": 6500, "temperature": 0.6}}
    hint = ""
    for attempt in range(3):
        # 11-28：重寫時告訴模型上一次哪裡不合格（原本只是原樣重寫，#32 #75 三次都用「第一個」被擋）
        body["messages"][0]["content"] = PROMPT + post["clean"] + hint
        req = urllib.request.Request(LLM, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        reply = json.load(urllib.request.urlopen(req, timeout=900))
        text = reply["message"]["content"]
        m = re.search(r"\{.*\}", text, re.S)
        try:
            js = json.loads(m.group(0))
            slides = js["slides"]
            slides_intro = str(js.get("intro") or "").strip()
        except Exception:
            print(f"第 {attempt + 1} 次：格式不對，重寫（停止原因 {reply.get('done_reason')}、產生 {reply.get('eval_count')} token、"
                  f"思考 {len(reply['message'].get('thinking') or '')} 字、內容 {len(text)} 字）", flush=True)
            if reply.get("done_reason") == "length":       # 12-02 #83：思考用光 6500 token、JSON 一個字都沒寫（重寫時原本什麼都沒說）
                hint = ("\n\n【上一次想太久，JSON 還沒寫字數就用完了】這次規則看過一遍就好、不用逐條反覆檢查，"
                        "分好頁就直接輸出 JSON。")
            continue
        allt = json.dumps(slides, ensure_ascii=False)
        bad = [w for w in BANNED if w in allt]
        n = sum(len(s.get("narration", "")) for s in slides)
        if not 25 <= len(slides_intro) <= 80 or any(w in slides_intro for w in BANNED + ["大家好", "http"]):
            print(f"第 {attempt + 1} 次：店長大綱不合格（{len(slides_intro)} 字），改用主題組的句子", flush=True)
            slides_intro = ""                                  # render_slides.intro_text 會用主題組一句，影片照做
        if bad or not 5 <= len(slides) <= 6 or not 130 <= n <= 300 or "http" in allt:
            print(f"第 {attempt + 1} 次：不合格（禁用詞 {bad}、{len(slides)} 頁、旁白 {n} 字），重寫", flush=True)
            hint = (f"\n\n【上一版不合格，這次要改正】禁用詞 {'、'.join(bad) or '無'}；頁數 {len(slides)}（要 5～6 頁）；"
                    f"旁白總字數 {n}（要 130～300 字）。")
            if len(slides) < 5:                             # 12-02 #83：貼文重點少，只寫出 4 頁
                hint += ("貼文重點不夠分頁時，可以把貼文開頭描述的生活情境單獨做成一頁（照貼文原意，"
                         "不要新增貼文沒有的做法或說法）。")
            continue
        return slides_intro, slides
    sys.exit("投影片稿三次都不合格")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft-id", type=int)
    ap.add_argument("--today", action="store_true")
    ap.add_argument("--voice", default="serena")
    a = ap.parse_args()
    post = fetch(a.draft_id)
    d = f"{OUT}/{str(post['day'])}_{post['id']}"
    os.makedirs(d, exist_ok=True)
    print(f"草稿 #{post['id']}《{post['topic']}》", flush=True)
    sp = f"{d}/slides.json"
    if not os.path.exists(sp):
        intro, slides = write_slides(post)
        # 12-02 #88：草稿題目是整句（「戴上或拿下助聽器時，坐在桌前…」）→ 大綱頁擠成 4 行、粉專／YouTube 標題也是整句。
        #   11-28 起都是手動改成第 1 頁短標題，改成自動（和 make_short.py 標題同一個門檻）；原題留在 topic_orig。
        if len(post.get("topic") or "") > 14 and slides and slides[0].get("title"):
            post["topic_orig"], post["topic"] = post["topic"], slides[0]["title"]
            print(f"草稿題目太長，改用第 1 頁標題「{post['topic']}」", flush=True)
        json.dump({"post": post, "intro": intro, "slides": slides}, open(sp, "w"), ensure_ascii=False, indent=1)
    print("投影片稿好了", flush=True)
    env = {**os.environ, "HF_HOME": "/mnt/hdd/models/tts/hf_cache", "HF_HUB_OFFLINE": "1"}
    subprocess.run(["nice", "-n", "19", "/home/john/studio/venv_qwentts/bin/python", f"{ROOT}/tts_slides.py", d, a.voice],
                   check=True, env=env)
    subprocess.run(["/home/john/studio/venv/bin/python", f"{ROOT}/render_slides.py", d], check=True)
    print(f"完成：{d}/knowledge.mp4", flush=True)
    # 12-02 john：「以後標準版和 shorts 都出，shorts 可以精簡」→ 直式短版；沒做成不影響標準版（19:30 只發標準版＋通知）
    r = subprocess.run(["/home/john/studio/venv/bin/python", f"{ROOT}/make_short.py", d])
    if r.returncode:
        print("短版沒做成（標準版不受影響）", flush=True)


if __name__ == "__main__":
    main()
