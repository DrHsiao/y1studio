"""煽情加工（john 11-14：「笑點和哭點都交給 AI 來煽動」）：Flash-Next 讀小劇場劇本，
決定笑點／哭點、補台詞、配音標記與引擎、台語改寫（依語言分配）。輸出 episodes/mini/mtNN.voice.json，之後 Claude 審。"""
import json, os, re, sys, time, urllib.request
URL = "http://127.0.0.1:11436/api/chat"
MODEL = "qwen3.8-flash-next:125b-a6b-q4_K_M"
P = "/home/john/studio/series/drama01/episodes/mini"
RULE = """你是台灣電視劇的導演兼配音指導。幫下面這支 60～90 秒小劇場做「煽情加工」：決定笑點和哭點，讓觀眾笑出來、眼眶紅。
規則（一定要遵守）：
1. 笑點只能來自個性、反差、嘴硬、笨拙、誤會；不准拿聽不到、聽錯當笑點。
2. 哭點只能來自家人、遺憾、被理解、說不出口的話；不准用「戴上助聽器終於聽見」或任何使用前後對比；不把聽損寫成可憐。
3. 不寫療效、不提價格品牌；身體狀況交給醫師。台灣用語、繁體中文；畫面字幕一律國語。
4. 語言分配：林秀英講台語為主（跟孫女講國語夾台語）；店長講國語，跟秀英說話會切台語；小薇國語夾台語；以凡、許安、小芸講國語。台語句子用教育部推薦台語漢字寫，另給國語字幕。
5. 可以改寫或新增最多 2 句台詞讓笑點更響、哭點更深；旁白也可以。不要改劇情走向。
6. 配音標記（只用在 CosyVoice 的句子）：笑聲 [laughter]、換氣 [breath]、加重 <strong>詞</strong>。台語句子、或有這些標記的國語句子，引擎填 CosyVoice；其他國語句子填 Qwen，並把情緒寫成簡體逐項指令（情绪/语速/语调/音量）。
"""

# 11-14：一次全寫會被 num_ctx 8192 截斷（思考就用掉 ~3.3k token）→ 分三次：①笑點哭點＋秒數 ②③台詞前半、後半
FMT_A = """這一步只做標記。只輸出 JSON：{"笑點":[{"鏡":n,"強度":1-3,"為什麼":"30 字內"}],"哭點":[{"鏡":n,"強度":1-3,"為什麼":"30 字內"}],"鏡頭秒數調整":[{"鏡":n,"秒":數字}]}"""
FMT_B = """這一步只寫第 {a}～{b} 鏡的台詞（依上面標好的笑點哭點）。只輸出 JSON：{{"台詞":[{{"鏡":n,"角色":"","語言":"國語或台語","配音文字":"送配音引擎的文字（含標記；台語用台語漢字）","字幕":"台語句子才填國語字幕，國語句子留空","引擎":"Qwen或CosyVoice","情緒":"Qwen 句子才填，簡體 30 字內"}}]}}"""


def ask(prompt, think="high"):
    """①創意（笑點哭點）用 high；②台詞轉格式用 medium，被截斷再退 low（num_ctx 固定 8192，high 的思考會把答案擠掉）。"""
    levels = {"high": ["high", "high", "medium"], "medium": ["medium", "medium", "low"]}[think]
    for attempt, lv in enumerate(levels):
        body = {"model": MODEL, "stream": False, "think": lv, "messages": [{"role": "user", "content": prompt}],
                "options": {"num_ctx": 8192, "num_predict": 5600, "temperature": 0.7}}
        t = time.time()
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(URL, data=json.dumps(body).encode(),
                                                                        headers={"Content-Type": "application/json"}), timeout=1200))
        except Exception as e:                           # 逾時（例：跟客服請求擠在一起）就重試
            print(f"  第 {attempt + 1} 次連線失敗：{e}", flush=True)
            continue
        m = re.search(r"\{.*\}", r["message"]["content"], re.S)
        try:
            out = json.loads(m.group(0))
            print(f"  第 {attempt + 1} 次 OK（think {lv}），{r.get('eval_count')} token，{time.time() - t:.0f} 秒", flush=True)
            return out
        except Exception:
            print(f"  第 {attempt + 1} 次失敗（think {lv}，{r.get('done_reason')}，{r.get('eval_count')} token）", flush=True)
    return None


for sid in sys.argv[1:] or ["mt01", "mt02", "mt03", "mt04"]:
    if os.path.exists(f"{P}/{sid}.voice.json"):
        continue
    d = json.load(open(f"{P}/{sid}.json"))
    src = json.dumps({"片名": d["片名"], "一句話": d["一句話"], "鏡頭": [{k: s[k] for k in ("鏡", "畫面", "秒")} for s in d["鏡頭"]],
                      "台詞": d["台詞"]}, ensure_ascii=False)
    print(sid, "①笑點哭點", flush=True)
    a = ask(RULE + "\n\n【劇本】\n" + src + "\n\n" + FMT_A)
    marks = json.dumps({k: a.get(k, []) for k in ("笑點", "哭點")}, ensure_ascii=False)
    shots = sorted({int(l["鏡"]) for l in d["台詞"]})
    lines, ok = [], a is not None
    if a is None:
        print(sid, "①失敗，跳過", flush=True); continue
    groups, cur = [], []
    for l in d["台詞"]:                                   # 每次最多 4 句
        cur.append(l)
        if len(cur) == 4:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    for part in groups:
        lo, hi = int(part[0]["鏡"]), int(part[-1]["鏡"])
        if not part:
            continue
        print(sid, f"②台詞 第 {lo}～{hi} 鏡", flush=True)
        src2 = json.dumps({"片名": d["片名"], "這段台詞": part}, ensure_ascii=False)
        b = ask(RULE + "\n\n【已標好的笑點哭點】\n" + marks + "\n\n【劇本這一段】\n" + src2 + "\n\n" + FMT_B.format(a=lo, b=hi), think="medium")
        if b is None:
            ok = False; break
        lines += b.get("台詞", [])
    if not ok:
        print(sid, "台詞失敗，跳過", flush=True); continue
    out = {**a, "台詞": sorted(lines, key=lambda l: int(l["鏡"]))}
    json.dump(out, open(f"{P}/{sid}.voice.json", "w"), ensure_ascii=False, indent=1)
    print(sid, "完成", len(lines), "句", flush=True)
