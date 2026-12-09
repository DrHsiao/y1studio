import glob, os, whisper
m = whisper.load_model("small", download_root="/root/.cache/huggingface/whisper")
for f in sorted(glob.glob("/voice/ga_*.wav")):
    r = m.transcribe(f, language="zh", initial_prompt="以下是繁體中文的句子。")
    print(os.path.basename(f), "→", r["text"].strip(), flush=True)
