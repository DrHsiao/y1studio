import sys, whisper
m = whisper.load_model("small", download_root="/root/.cache/huggingface/whisper")
for f in sys.argv[1:]:
    r = m.transcribe(f, language="zh", initial_prompt="以下是繁體中文的句子。")
    print(f.split('/')[-1], "→", r["text"].strip(), "｜", [(round(s["start"],1), round(s["end"],1)) for s in r["segments"]], flush=True)
