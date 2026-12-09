"""第三輪（john：「換成中國大陸模型，年輕無口音的來比較看看」）。CPU、8 執行緒、nice 19。
① VoiceDesign：年輕、標準普通話、不刻意捲舌、沒兒化音、語調平順（中、英文描述）
② CustomVoice：官方預設的中文女聲（下載好才跑）"""
import os, sys, time
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

OUT = "/mnt/hdd/studio/voice/20261114"
torch.set_num_threads(8)
LINES = {"a": "媽總說沒關係，可是我知道，她很想聽清楚。", "b": "這次，換我陪她去做聽力檢查。",
         "chk": "阿嬤，星期六我和妳一起去，順便把垃圾拿去倒。"}
DESIGN = {
    "y_zh": "25歲左右的年輕女性，說標準普通話，沒有任何地方口音；咬字清楚但不刻意捲舌，沒有兒化音；"
            "語調平順自然、起伏小，聲音溫柔乾淨，像在對家人說話。",
    "y_en": "A young woman around 25 speaking clear standard Mandarin with no regional accent. Light, natural "
            "articulation without heavy retroflex sounds or erhua. Smooth, even intonation; soft, clean and warm voice.",
}
STYLE = "語氣溫柔、平順自然，像在對家人說話。"

def run(tag, fn):
    for l, text in LINES.items():
        out = f"{OUT}/{tag}_{l}.wav"
        if os.path.exists(out):
            continue
        torch.manual_seed(1); t = time.time()
        wavs, sr = fn(text)
        sf.write(out, wavs[0], sr)
        print(f"{os.path.basename(out)} {len(wavs[0]) / sr:.1f} 秒，花 {time.time() - t:.0f} 秒", flush=True)

def load(repo):
    return Qwen3TTSModel.from_pretrained(snapshot_download(repo, local_files_only=True), device_map="cpu",
                                         dtype=torch.float32, attn_implementation="sdpa")

if "design" in sys.argv:
    m = load("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign")
    for k, ins in DESIGN.items():
        run(f"qwen3_{k}", lambda text, ins=ins: m.generate_voice_design(text=text, instruct=ins, language="Chinese"))
if "custom" in sys.argv:
    m = load("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice")
    spks = sorted(m.get_supported_speakers() or [])
    print("預設聲音：", spks, flush=True)
    want = [s for s in spks if s.lower() in ("vivian", "serena")] or spks
    for s in want:
        run(f"qwen3_cv_{s.lower()}", lambda text, s=s: m.generate_custom_voice(text=text, speaker=s, language="Chinese", instruct=STYLE))
print("完成", flush=True)
