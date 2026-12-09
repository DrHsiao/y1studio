"""第一季 20 集大綱草稿：交給本機 Flash-Next（預製工作＝think high；共用 ollama 一律 num_ctx 8192）。
每次寫 5 集、分 4 次，後面附前面各集的一句話保持連貫。輸出 arcs/season01_outline_draft.{json,md}。"""
import json
import re
import time
import urllib.request

URL = "http://127.0.0.1:11436/api/chat"
MODEL = "qwen3.8-flash-next:125b-a6b-q4_K_M"
P = "/home/john/studio/series/drama01"

BRIEF = """你是台灣電視劇編劇。幫一部網路連續劇擬第一季大綱。全部用繁體中文、台灣用語。

【劇名】暫名《巷口的回聲》。每集 3～5 分鐘，以靜態分鏡加旁白為主，字幕全程開著。第一季 20 集，約一個月播完。
【時空】現代，台北中正區一條老巷子，附近有早餐店、傳統市場、公車站、小公園，巷口有一間助聽器門市。
【三位主角，互不相識，同住在這條巷子附近】
1. 林秀英，72 歲，退休裁縫，獨居老公寓。聽力慢慢退化，好強愛面子，不肯承認。秘密：年輕時被迫把剛出生的兒子送人，偷偷留著一件自己縫的小衣服。女兒（45 歲，在外縣市工作，週末回來）、孫女小芸（6 歲）。
2. 陳以凡，32 歲，錄音師（混音），剛搬進這條巷子租屋。一側突發性聽損，怕丟工作，瞞著老闆和所有人。父親是養子，已過世，遺物裡有一件手工縫的小衣服。內向、完美主義。
3. 許安，27 歲，天生重度聽損，戴助聽器，會手語也會說話，讀唇很厲害。繼承爸媽的巷口早餐店，晚上畫插畫。開朗獨立，討厭被可憐。秘密：在網路上匿名回覆一位「聽不清楚的錄音師」的求助文，兩人越聊越深，她不知道就是每天來買早餐、話很少的以凡。
【固定配角】助聽器門市的店長：三人都會來店裡（許安定期保養、秀英被女兒帶來選購、以凡先看醫生後來詢問），店長身邊的線索拼得起三人的關係，但他自己沒發現。
【戲劇反諷，觀眾知道、角色不知道】秀英送走的兒子＝以凡的父親（兩件小衣服是同一個人縫的）；網路知己就是彼此；以凡的聽損；許安讀唇讀到別人不想讓她知道的話。每集只讓觀眾多知道一點，角色一直擦身而過。
【主線】第 1～5 集：三條線平行，三人各自第一次走進門市，彼此擦身而過。第 6～10 集：巧合累積，以凡的聽損被許安看出來，秀英在門市撿到以凡掉的東西，網路知己越聊越深。第 11～15 集：網路知己差點相認，小衣服的秘密浮出，店長身邊線索越來越多。第 16～19 集：誤會到最高點，以凡工作危機，秀英家裡出事。第 20 集：三人在門市碰頭，揭露一部分真相，留第二季鉤子。
【一定要遵守】狗血、有懸念、每集結尾留鉤子，但不拿聽損開玩笑，不把聽損寫成可憐或需要被拯救；助聽器不寫療效、不寫「戴了就聽得清楚」、不做使用前後比較；不提價格、優惠、品牌；突然聽不到要先看耳鼻喉科醫師；台灣生活細節要對（倒垃圾是晚上等垃圾車）。"""

FORMAT = """只輸出 JSON 陣列，不要其他文字。每集一個物件，欄位：
"集"(數字)、"標題"(8 字內)、"一句話"(這集在講什麼，40 字內)、"秀英"、"以凡"、"許安"(各自這集的事，各 40 字內)、
"門市"(這集門市裡發生什麼，沒有就寫「無」)、"擦身"(三人怎麼差一點碰到或說破)、"觀眾新知道"(這集只讓觀眾多知道的一件事)、"鉤子"(結尾懸念，30 字內)。"""


def chat(prompt):
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "stream": False, "think": "high",
            "options": {"num_ctx": 8192, "num_predict": 6000, "temperature": 0.8}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=900))
    return r["message"]["content"], r.get("eval_count", 0)


eps = []
for start in (1, 6, 11, 16):
    prev = "\n".join(f"第{e['集']}集《{e['標題']}》：{e['一句話']}｜鉤子：{e['鉤子']}" for e in eps)
    prompt = BRIEF + (f"\n\n【已寫好的前幾集】\n{prev}" if prev else "") + \
        f"\n\n現在寫第 {start}～{start + 4} 集。\n" + FORMAT
    for attempt in range(3):
        t = time.time()
        text, n = chat(prompt)
        m = re.search(r"\[.*\]", text, re.S)
        try:
            got = json.loads(m.group(0)) if m else []
            got = [e for e in got if start <= int(e.get("集", 0)) <= start + 4]
        except Exception:
            got = []
        print(f"第 {start}～{start + 4} 集：第 {attempt + 1} 次，{len(got)} 集，{n} tokens，{time.time() - t:.0f} 秒", flush=True)
        if len(got) == 5:
            eps += got
            break
json.dump(eps, open(f"{P}/arcs/season01_outline_draft.json", "w"), ensure_ascii=False, indent=1)
md = ["# 第一季大綱草稿（Flash-Next 擬，2026-11-14，待 john 確認）", ""]
for e in eps:
    md += [f"## 第 {e['集']} 集《{e['標題']}》", "", e["一句話"], "",
           f"- 秀英：{e['秀英']}", f"- 以凡：{e['以凡']}", f"- 許安：{e['許安']}", f"- 門市：{e['門市']}",
           f"- 擦身：{e['擦身']}", f"- 觀眾新知道：{e['觀眾新知道']}", f"- 鉤子：{e['鉤子']}", ""]
open(f"{P}/arcs/season01_outline_draft.md", "w").write("\n".join(md))
print("完成", len(eps), "集")
