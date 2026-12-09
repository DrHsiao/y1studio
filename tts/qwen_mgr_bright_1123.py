"""11-23 john：「可以把店長的聲音加上明朗的情緒嗎？」—— Qwen3-TTS Base 仿聲沒有語氣指令 → 換較輕快的參考片段＋台詞加驚嘆號／喔。
參考＝11-18 店長本人錄音（去迴音版），只當仿聲參考、不公開。CPU 8 執行緒、nice 19。"""
import os, time
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

OUT = "/mnt/hdd/studio/voice/20261123/bright"
SRC = "/home/john/studio/misc/店長聲音_1118/3_去迴音增強.wav"
torch.set_num_threads(8)
REFS = {"sun": ((13.0, 21.0), "今天的天氣還不錯，陽光從窗戶照進來，感覺非常舒服。"),
        "eat": ((36.0, 49.0), "你今天吃早餐了嗎？如果還沒有，請記得先吃東西，不要讓自己餓著肚子工作。")}
LINES = {"intro": "大家好！我是睿聲中正門市的驗配師！",
         "outro": "聽力或助聽器有問題，歡迎來門市找我們聊聊喔！"}
y, sr = sf.read(SRC)
if y.ndim > 1:
    y = y.mean(axis=1)
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base", local_files_only=True), device_map="cpu", dtype=torch.float32)
for tag, ((a, b), rt) in REFS.items():
    ref = f"{OUT}/ref_{tag}.wav"
    sf.write(ref, y[int(a * sr):int(b * sr)], sr)
    prompt = m.create_voice_clone_prompt(ref_audio=ref, ref_text=rt)
    for k, text in LINES.items():
        for seed in (1, 7):
            out = f"{OUT}/q_{tag}_{k}_s{seed}.wav"
            if os.path.exists(out):
                continue
            torch.manual_seed(seed); t = time.time()
            wavs, osr = m.generate_voice_clone(text=text, language="Chinese", voice_clone_prompt=prompt)
            sf.write(out, wavs[0], osr)
            print(f"{os.path.basename(out)} {len(wavs[0]) / osr:.1f} 秒（花 {time.time() - t:.0f} 秒）", flush=True)
