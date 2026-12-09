"""11-26 配音初稿核對：Whisper small（CPU）辨識每句，跟送模型的台詞比相符度（台語只看有沒有出聲、長度，不比字）。
容器內：/voice＝draft_1126、/models＝hf_cache/whisper。輸出 /voice/asr.jsonl"""
import difflib, json, re
import whisper
m = whisper.load_model("small", download_root="/models", device="cpu")
import os
J = json.load(open("/voice/jobs.json", encoding="utf-8"))["jobs"]
IDS = [x for x in os.environ.get("IDS", "").split(",") if x]
J = [j for j in J if not IDS or j["id"] in IDS]
OUTF = os.environ.get("OUT", "/voice/asr.jsonl")
norm = lambda s: re.sub(r"\[[a-z]+\]|</?strong>|[\W_]+", "", s)
with open(OUTF, "w", encoding="utf-8") as fo:
    for j in J:
        r = m.transcribe(f"/voice/{j['id']}.wav", language="zh", fp16=False,
                         initial_prompt="以下是台灣國語，助聽器門市的對話。" if j["lang"] != "台語" else "以下是台語。")
        t = r["text"]
        ratio = difflib.SequenceMatcher(None, norm(j["text"]), norm(t)).ratio()
        o = {"id": j["id"], "lang": j["lang"], "相符": round(ratio, 2), "原文": j["text"], "辨識": t}
        fo.write(json.dumps(o, ensure_ascii=False) + "\n"); fo.flush()
        print(json.dumps(o, ensure_ascii=False), flush=True)
