"""Qwen3-TTS 用文字描述做出角色聲音（試聽用，2026-11-14）。只用 CPU（白天顯卡要留給線上服務）。

輸出 /mnt/hdd/studio/voice/20261114/qwen_<聲音>_<句子>_s<種子>.wav
"""
import os
import sys
import time

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

OUT = "/mnt/hdd/studio/voice/20261114"
os.makedirs(OUT, exist_ok=True)
torch.set_num_threads(int(os.environ.get("THREADS", 32)))

VOICES = {
    "n1": "45歲左右的台灣女性，說帶台灣口音的國語。聲音溫柔、溫暖、略帶感性，語速稍慢，像在對家人說心裡話的旁白。",
    "n2": "40歲左右的台灣女性，說帶台灣口音的國語。音色清亮自然，語氣真誠平穩，語速適中，像紀錄片的旁白。",
    "boy": "5歲左右的台灣小男孩，聲音稚嫩可愛，非常開心興奮，大聲喊人。",
}
LINES = {
    "a": "媽總說沒關係，可是我知道，她很想聽清楚。",
    "b": "這次，換我陪她去做聽力檢查。",
    "chk": "阿嬤，星期六我和妳一起去，順便把垃圾拿去倒。",
    "ama": "阿嬤！",
}
PLAN = [("n1", "a"), ("n1", "b"), ("n1", "chk"), ("n2", "a"), ("n2", "b"), ("n2", "chk"),
        ("boy", "ama"), ("boy", "chk")]
SEEDS = [int(s) for s in os.environ.get("SEEDS", "1").split(",")]

t0 = time.time()
from huggingface_hub import snapshot_download
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", local_files_only=True), device_map="cpu",
                                  dtype=torch.float32, attn_implementation="sdpa")
print(f"載入 {time.time() - t0:.0f} 秒", flush=True)
for v, l in PLAN:
    for seed in SEEDS:
        out = f"{OUT}/qwen_{v}_{l}_s{seed}.wav"
        if os.path.exists(out):
            continue
        torch.manual_seed(seed)
        t = time.time()
        wavs, sr = m.generate_voice_design(text=LINES[l], instruct=VOICES[v], language="Chinese")
        sf.write(out, wavs[0], sr)
        print(f"{os.path.basename(out)}：{len(wavs[0]) / sr:.1f} 秒音檔，花 {time.time() - t:.0f} 秒", flush=True)
print("完成", flush=True)
