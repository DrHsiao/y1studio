"""讀音檢查句改用同音字：阿嬤→阿麻（ㄇㄚˊ）、垃圾→樂色（ㄌㄜˋ ㄙㄜˋ）。字幕照樣顯示原字。"""
import os, time, soundfile as sf, torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(8)
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
for s in ("serena", "vivian"):
    torch.manual_seed(1); t = time.time()
    w, sr = m.generate_custom_voice(text="阿麻，星期六我和妳一起去，順便把樂色拿去倒。", speaker=s, language="Chinese",
                                    instruct="語氣溫柔、平順自然，像在對家人說話。")
    sf.write(f"/mnt/hdd/studio/voice/20261114/qwen3_cv_{s}_chk2.wav", w[0], sr)
    print(s, round(len(w[0]) / sr, 1), "秒，花", round(time.time() - t), "秒", flush=True)
