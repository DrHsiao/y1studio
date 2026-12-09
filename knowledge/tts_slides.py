"""投影片旁白逐句配音（Qwen3-TTS CustomVoice，CPU 8 執行緒）。用法：tts_slides.py <資料夾> [聲音]
送模型：簡體＋同音字（阿嬤→阿骂、垃圾→乐色）；字幕用繁體原句。逐句做，字幕才對得準。"""
import json
import os
import re
import sys
import time

import opencc
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

d, voice = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "serena")
torch.set_num_threads(8)
T2S = opencc.OpenCC("t2s")
HOMO = {"阿嬤": "阿骂", "阿嫲": "阿骂", "垃圾": "乐色"}
STYLE = ("情绪: 亲切温和，带着关心.\n语速: 稍快，明快自然，不要在句子中间停太久.\n"
         "语调: 平稳清楚，重点处稍微加重.\n音量: 正常讲解音量.\n角色: 像听力师耐心地向长辈说明.")


def to_model(s):
    for a, b in HOMO.items():
        s = s.replace(a, b)
    return T2S.convert(s)


def sentences(text):
    parts = re.findall(r"[^。！？!?]+[。！？!?]?", text.strip())
    return [p.strip() for p in parts if p.strip()]


slides = json.load(open(f"{d}/slides.json"))["slides"]
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
out = []
for i, s in enumerate(slides):
    lines = []
    for j, sent in enumerate(sentences(s.get("narration", ""))):
        f = f"{d}/v_{i:02d}_{j:02d}.wav"
        if not os.path.exists(f):
            torch.manual_seed(1)
            t = time.time()
            w, sr = m.generate_custom_voice(text=to_model(sent), speaker=voice, language="Chinese", instruct=STYLE)
            sf.write(f, w[0], sr)
            print(f"第 {i + 1} 頁第 {j + 1} 句 {len(w[0]) / sr:.1f} 秒（花 {time.time() - t:.0f} 秒）：{sent}", flush=True)
        info = sf.info(f)
        lines.append({"text": sent, "wav": f, "dur": round(info.frames / info.samplerate, 2)})
    out.append({"slide": i, "lines": lines})
json.dump(out, open(f"{d}/tts.json", "w"), ensure_ascii=False, indent=1)
