"""第二輪（john：「台灣地區國語比較沒有卷舌音」「大陸模型如果語氣比較平順的，也可以納入考慮」）
① VoiceDesign：描述裡明講台灣國語、不捲舌、沒有兒化音、語調平順（中、英文描述各一）
② Base 仿聲：參考聲音用 BreezyVoice 內附台灣語者範例（僅測口音，不放成片）
只用 CPU（8 執行緒、nice 19，不影響白天客服）。"""
import os, time
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

OUT = "/mnt/hdd/studio/voice/20261114"
torch.set_num_threads(8)
LINES = {"a": "媽總說沒關係，可是我知道，她很想聽清楚。", "b": "這次，換我陪她去做聽力檢查。",
         "chk": "阿嬤，星期六我和妳一起去，順便把垃圾拿去倒。"}
DESIGN = {
    "tw_zh": "台灣女性，約四十五歲，說道地的台灣國語：不捲舌（ㄓㄔㄕ念得輕，接近ㄗㄘㄙ），完全沒有兒化音，"
             "語調平順柔和、起伏小，咬字輕鬆自然，像台灣電視廣告裡溫暖真誠的旁白。",
    "tw_en": "A Taiwanese woman in her mid-40s speaking Taiwanese Mandarin (Taiwan Guoyu) with a soft Taipei accent: "
             "no retroflex curl, no erhua, gentle and even intonation, relaxed articulation, warm and sincere narration "
             "like a Taiwanese TV commercial.",
}
REF_WAV = "/home/john/studio/tts/BreezyVoice/data/example.wav"
REF_TEXT = "在密碼學中，加密是將明文資訊改變為難以讀取的密文內容，使之不可讀的方法。只有擁有解密方法的對象，經由解密過程，才能將密文還原為正常可讀的內容。"

def run(m, tag, fn):
    for l, text in LINES.items():
        out = f"{OUT}/{tag}_{l}.wav"
        if os.path.exists(out):
            continue
        torch.manual_seed(1); t = time.time()
        wavs, sr = fn(text)
        sf.write(out, wavs[0], sr)
        print(f"{os.path.basename(out)} {len(wavs[0]) / sr:.1f} 秒，花 {time.time() - t:.0f} 秒", flush=True)

m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
for k, ins in DESIGN.items():
    run(m, f"qwen2_{k}", lambda text, ins=ins: m.generate_voice_design(text=text, instruct=ins, language="Chinese"))
del m
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
prompt = m.create_voice_clone_prompt(ref_audio=REF_WAV, ref_text=REF_TEXT)
run(m, "qwen2_clone_twref", lambda text: m.generate_voice_clone(text=text, language="Chinese", voice_clone_prompt=prompt))
print("完成", flush=True)
