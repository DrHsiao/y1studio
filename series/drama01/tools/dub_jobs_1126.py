"""11-26 john「連續劇的進度如何？新的分鏡和配音再看一次」→ 小劇場 mt01～mt04 配音初稿（第一次正式配音）。
這支只排工作：讀 episodes/mini/mtNN.voice.json → voice/draft_1126/jobs.json。
- 引擎照 voice.json 的「引擎」：Qwen＝Qwen3-TTS Base 仿聲（dub_qwen_1126.py，本機 CPU）；
  CosyVoice＝Fun-CosyVoice3（dub_cosy_1126.py，容器 CPU），台語用閩南話指令，國語用 cross_lingual（保留 [laughter][breath]）。
- 聲音：店長＝11-18 本人錄音仿聲（11-23 q1 那段參考，只當參考、不公開）；許安＝an_A；以凡＝yifan_B；秀英＝grandma2。
  「旁白」（沒寫是誰的內心）待選 → 初稿先用店長的聲音。
- 送模型：簡體＋同音字（阿嬤→阿骂、垃圾→乐色；字幕照原字）；台語台詞照台語漢字不轉。
用法：python3 dub_jobs_1126.py"""
import json
import re

import opencc

EP = "/home/john/studio/series/drama01/episodes/mini"
OUT = "/mnt/hdd/studio/series/drama01/voice/draft_1126"
REF = {  # 角色 → (參考音檔, 參考音檔的文字)
    "mgr": ("refs/mgr.wav", "今天的天氣還不錯，陽光從窗戶照進來，感覺非常舒服。"),
    "an": ("refs/an.wav", "安心早餐嘛，就这个水准。"),
    "yifan": ("refs/yifan.wav", "她说当天就回去的时候没有看我。她看的是手里那颗耳模。"),
    "xiuying": ("refs/xiuying.wav", "乖孙，过来让阿骂看看。"),
}
T2S = opencc.OpenCC("t2s")


def who(role: str) -> str:
    if "秀英" in role:
        return "xiuying"
    if "許安" in role:
        return "an"
    if "以凡" in role:
        return "yifan"
    return "mgr"            # 店長、旁白（店長）、旁白（待選，先用店長）


def for_model(text: str, lang: str, keep_tags: bool) -> str:
    if lang == "台語":
        return text if keep_tags else re.sub(r"\[[a-z]+\]|</?strong>", "", text)
    t = text.replace("阿嬤", "阿罵").replace("垃圾", "樂色")
    if not keep_tags:
        t = re.sub(r"\[[a-z]+\]|</?strong>", "", t)
    return T2S.convert(t).strip()


def subtitle(line) -> str:
    s = line.get("字幕") or line["配音文字"]
    return re.sub(r"\[[a-z]+\]|</?strong>", "", s).strip()


jobs = []
for m in ("mt01", "mt02", "mt03", "mt04"):
    v = json.load(open(f"{EP}/{m}.voice.json", encoding="utf-8"))
    for k, ln in enumerate(v["台詞"]):
        eng = "cosy" if ln.get("引擎") == "CosyVoice" or ln["語言"] == "台語" else "qwen"
        c = who(ln["角色"])
        jobs.append({"id": f"{m}_s{ln['鏡']:02d}_{k:02d}_{c}", "ep": m, "shot": ln["鏡"], "role": ln["角色"], "voice": c,
                     "lang": ln["語言"], "engine": eng,
                     "mode": "minnan" if ln["語言"] == "台語" else ("cross" if eng == "cosy" else "clone"),
                     "text": for_model(ln["配音文字"], ln["語言"], eng == "cosy"), "sub": subtitle(ln),
                     "ref": REF[c][0], "ref_text": REF[c][1]})
json.dump({"refs": REF, "jobs": jobs}, open(f"{OUT}/jobs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(jobs), "句：qwen", sum(j["engine"] == "qwen" for j in jobs), "／cosy", sum(j["engine"] == "cosy" for j in jobs))
for j in jobs:
    print(j["id"], j["engine"], j["mode"], j["text"][:40])
