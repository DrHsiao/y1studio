"""小孩聲音（john 11-14：官方示範「体现撒娇稚嫩的萝莉女声…」有小孩的感覺）→ 照官方寫法寫具體聲學描述。"""
import time, soundfile as sf, torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(8)
OUT = "/mnt/hdd/studio/voice/20261114"
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
KIDS = {
    "cast_vd_boy3": ("阿骂！阿骂！我回来了！",
                     "体现天真稚嫩的小男孩声音，五六岁，音调偏高、清脆响亮，起伏明显，带着兴奋和雀跃，像一路跑进家门大声喊奶奶。"),
    "cast_vd_girl_official": ("阿骂！阿骂！我回来了！",
                              "体现撒娇稚嫩的萝莉女声，音调偏高且起伏明显，营造出黏人、做作又刻意卖萌的听觉效果。"),
    "cast_vd_girl_natural": ("阿骂！阿骂！我回来了！",
                             "体现天真稚嫩的小女孩声音，五六岁，音调偏高且起伏明显，自然可爱、黏人撒娇，开心地扑向奶奶。"),
}
for tag, (text, ins) in KIDS.items():
    for seed in (1, 2):
        torch.manual_seed(seed); t = time.time()
        w, sr = m.generate_voice_design(text=text, instruct=ins, language="Chinese")
        sf.write(f"{OUT}/{tag}_s{seed}.wav", w[0], sr)
        print(f"{tag}_s{seed}", round(len(w[0]) / sr, 1), "秒，花", round(time.time() - t), "秒", flush=True)
print("完成", flush=True)
