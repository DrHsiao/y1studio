"""配音核對（rules.md：每句做完用語音辨識比對，漏字、念錯就換種子重做）。Whisper small、CPU。
用法：asr_check.py <wav 資料夾> <json：{"檔名前綴": "台詞（簡體）"}>"""
import json, sys, os, glob, difflib, re
import whisper
m = whisper.load_model("small", download_root="/models")
d, ref = sys.argv[1], json.loads(sys.argv[2])
norm = lambda s: re.sub(r"[\W_]+", "", s)
for f in sorted(glob.glob(f"{d}/*.wav")):
    key = next((k for k in ref if os.path.basename(f).endswith(k + ".wav")), None)
    if not key:
        continue
    t = m.transcribe(f, language="zh", initial_prompt="以下是普通话的句子。")["text"]
    r = difflib.SequenceMatcher(None, norm(ref[key]), norm(t)).ratio()
    print(json.dumps({"檔": os.path.basename(f), "相符": round(r, 2), "辨識": t}, ensure_ascii=False), flush=True)
