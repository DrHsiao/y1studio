"""依設定表＋骨架，請 Flash-Next 把 20 集展開成大綱（預製＝think high；共用 ollama num_ctx 8192）。
每次 4 集、分 5 次；骨架不能改，只補細節。輸出 arcs/season01_outline_v2.{json,md}。"""
import json
import re
import time
import urllib.request

URL = "http://127.0.0.1:11436/api/chat"
MODEL = "qwen3.8-flash-next:125b-a6b-q4_K_M"
P = "/home/john/studio/series/drama01"
SETTINGS = open(f"{P}/bible/settings.md").read()
BEATS = [l for l in open(f"{P}/arcs/season01_beats.md").read().splitlines() if re.match(r"^\d+\. ", l)]
assert len(BEATS) == 20, len(BEATS)

HEAD = """你是台灣電視劇編劇。網路連續劇《巷口的回聲》，每集 3～5 分鐘，以靜態分鏡加旁白為主。三位主角：林秀英（72，聽力慢慢退化、嘴硬）、陳以凡（32，錄音師，左耳突發性聽損，瞞著別人）、許安（27，天生重度聽損、戴助聽器、會手語、讀唇厲害，經營安心早餐）。配角：秀英的女兒小薇、孫女小芸、睿聲助聽器店長。
全部用繁體中文、台灣用語。狗血有懸念，但不拿聽損開玩笑、不把聽損寫成可憐；助聽器不寫療效、不寫戴上就聽清楚、不提價格和品牌；真實醫院不寫名字。
下面是設定表，必須完全遵守（尤其年表、道具在誰手上、送養／收養用語、聽損的正確描寫）："""

FORMAT = """依照骨架把每一集展開。骨架裡的事件、反諷、鉤子都要保留，不可以改動或提前揭露，只補具體的畫面和細節。
只輸出 JSON 陣列，不要其他文字。每集一個物件，欄位：
"集"(數字)、"標題"(用骨架的標題)、"一句話"(40 字內)、"秀英"、"以凡"、"許安"(各自這集的事，各 50 字內，沒出場寫「無」)、
"門市"(這集門市發生什麼，沒有寫「無」)、"擦身"(三人怎麼差一點碰到或說破)、"觀眾新知道"、"鉤子"(30 字內)、"畫面"(這集最重要的 3 個畫面，用「；」隔開)。"""


def chat(prompt):
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "stream": False, "think": "high",
            "options": {"num_ctx": 8192, "num_predict": 4800, "temperature": 0.7}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=1200))
    return r["message"]["content"], r.get("eval_count", 0), r.get("prompt_eval_count", 0)


eps = []
for start in range(1, 21, 4):
    chunk = BEATS[start - 1:start + 3]
    prev = "\n".join(f"第{e['集']}集：{e['一句話']}" for e in eps[-6:])
    prompt = (HEAD + "\n\n" + SETTINGS + (f"\n\n【前面已寫好的集（摘要）】\n{prev}" if prev else "") +
              f"\n\n【這次要寫的骨架：第 {start}～{start + 3} 集】\n" + "\n".join(chunk) + "\n\n" + FORMAT)
    for attempt in range(3):
        t = time.time()
        text, n, pn = chat(prompt)
        m = re.search(r"\[.*\]", text, re.S)
        try:
            got = [e for e in json.loads(m.group(0)) if start <= int(e.get("集", 0)) <= start + 3] if m else []
        except Exception:
            got = []
        print(f"第 {start}～{start + 3} 集：第 {attempt + 1} 次，{len(got)} 集，輸入 {pn}／輸出 {n} tokens，{time.time() - t:.0f} 秒", flush=True)
        if len(got) == 4:
            eps += sorted(got, key=lambda e: int(e["集"]))
            break
json.dump(eps, open(f"{P}/arcs/season01_outline_v2.json", "w"), ensure_ascii=False, indent=1)
md = ["# 第一季大綱 v2（依設定表＋骨架，Flash-Next 展開，2026-11-14）", ""]
for e in eps:
    md += [f"## 第 {e['集']} 集《{e['標題']}》", "", e["一句話"], "",
           f"- 秀英：{e['秀英']}", f"- 以凡：{e['以凡']}", f"- 許安：{e['許安']}", f"- 門市：{e['門市']}",
           f"- 擦身：{e['擦身']}", f"- 觀眾新知道：{e['觀眾新知道']}", f"- 鉤子：{e['鉤子']}", f"- 畫面：{e.get('畫面', '')}", ""]
open(f"{P}/arcs/season01_outline_v2.md", "w").write("\n".join(md))
print("完成", len(eps), "集")
