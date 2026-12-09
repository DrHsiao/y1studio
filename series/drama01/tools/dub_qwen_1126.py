"""11-26 配音初稿：jobs.json 裡 engine=qwen 的句子 → Qwen3-TTS-12Hz-1.7B-Base 仿聲（ICL，參考音檔＋參考文字），CPU。
用法：nice -n 10 /home/john/studio/venv_qwentts/bin/python dub_qwen_1126.py [執行緒數]；已有的檔案跳過（可重跑續做）。"""
import json
import os
import sys
import time

import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

D = "/mnt/hdd/studio/series/drama01/voice/draft_1126"
torch.set_num_threads(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
J = json.load(open(f"{D}/jobs.json", encoding="utf-8"))
todo = [j for j in J["jobs"] if j["engine"] == "qwen" and not os.path.exists(f"{D}/{j['id']}.wav")]
print("要做", len(todo), "句", flush=True)
if todo:
    m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base", local_files_only=True),
                                      device_map="cpu", dtype=torch.float32)
    prompts = {}
    for j in todo:
        if j["voice"] not in prompts:
            prompts[j["voice"]] = m.create_voice_clone_prompt(ref_audio=f"{D}/{j['ref']}", ref_text=j["ref_text"],
                                                              x_vector_only_mode=False)
        torch.manual_seed(int(os.environ.get("SEED", "7")))
        t = time.time()
        wavs, sr = m.generate_voice_clone(text=j["text"], language="Chinese", voice_clone_prompt=prompts[j["voice"]])
        sf.write(f"{D}/{j['id']}.wav", wavs[0], sr)
        print(j["id"], f"{len(wavs[0]) / sr:.1f} 秒（花 {time.time() - t:.0f} 秒）", flush=True)
print("qwen 完成", flush=True)
