"""孫子「阿嬤！」：同音字「阿罵」（john 11-14 指定）避免念錯；VoiceDesign 小男孩，兩個種子。CPU。"""
import time, soundfile as sf, torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(8)
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
for seed in (1, 2, 3):
    torch.manual_seed(seed); t = time.time()
    w, sr = m.generate_voice_design(text="阿罵！", language="Chinese",
                                    instruct="5歲左右的小男孩，聲音稚嫩可愛，很開心興奮地大聲喊家人，咬字輕、不捲舌。")
    sf.write(f"/mnt/hdd/studio/voice/20261114/qwen3_boy_ama4_s{seed}.wav", w[0], sr)
    print(seed, round(len(w[0]) / sr, 2), "秒，花", round(time.time() - t), "秒", flush=True)
