"""11-23 john：「店長聲音可以從上次的片段錄音取出來用嗎？」
參考聲音＝11-18 店長本人錄的稿（/home/john/studio/misc/店長聲音_1118/，john 給、照「日常自然對話」稿念）；只當仿聲參考、不公開。
Qwen3-TTS 1.7B Base 仿聲（口音跟著參考聲音走：台灣人參考＝台灣國語）。參考兩種：原始（有房間迴音）、去迴音增強（可能改到音色）。
只用 CPU（8 執行緒、nice 19）。輸出 /mnt/hdd/studio/voice/20261123/mgr_{ref}_{line}.wav"""
import os, time
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

OUT = "/mnt/hdd/studio/voice/20261123"
SRC = "/home/john/studio/misc/店長聲音_1118"
torch.set_num_threads(8)
SEG = (36.0, 49.0)                                   # 「你今天吃早餐了嗎？…」對人說話的語氣，13 秒
REF_TEXT = "你今天吃早餐了嗎？如果還沒有，請記得先吃東西，不要讓自己餓著肚子工作。"
LINES = {"intro": "大家好，我是睿聲中正門市的驗配師。",
         "outro": "聽力或助聽器有問題，歡迎來門市找我們聊聊。"}

refs = {}
for tag, fn in (("raw", "1_原始.wav"), ("enh", "3_去迴音增強.wav")):
    y, sr = sf.read(f"{SRC}/{fn}")
    if y.ndim > 1:
        y = y.mean(axis=1)
    seg = y[int(SEG[0] * sr):int(SEG[1] * sr)]
    p = f"{OUT}/ref_{tag}.wav"
    sf.write(p, seg, sr)
    refs[tag] = p

from huggingface_hub import snapshot_download
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base", local_files_only=True), device_map="cpu", dtype=torch.float32)
for tag, ref in refs.items():
    prompt = m.create_voice_clone_prompt(ref_audio=ref, ref_text=REF_TEXT)
    for k, text in LINES.items():
        out = f"{OUT}/mgr_{tag}_{k}.wav"
        if os.path.exists(out):
            continue
        torch.manual_seed(1); t = time.time()
        wavs, sr = m.generate_voice_clone(text=text, language="Chinese", voice_clone_prompt=prompt)
        sf.write(out, wavs[0], sr)
        print(f"{tag} {k} {len(wavs[0]) / sr:.1f} 秒（花 {time.time() - t:.0f} 秒）", flush=True)
