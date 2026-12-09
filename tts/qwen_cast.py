"""選角試聽（john：「Serena 和 Vivian 帶感情的配音不錯，可以朝這個方向。我們全部的人選都可以用嗎？」）
① CustomVoice 9 個預設聲音都念同一段（簡體＋情緒指令）
② VoiceDesign：阿嬤、孫子（簡體＋情緒；阿嬤送「阿骂」音）。CPU、8 執行緒、nice 19。"""
import time, soundfile as sf, torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(8)
OUT = "/mnt/hdd/studio/voice/20261114"
TEXT = "妈总说没关系，可是我知道，她很想听清楚。"
INS = "带着心疼和不舍，声音微微哽咽，语速放慢，像是忍着眼泪。"
def load(r):
    return Qwen3TTSModel.from_pretrained(snapshot_download(r, local_files_only=True), device_map="cpu",
                                         dtype=torch.float32, attn_implementation="sdpa")
def save(tag, w, sr, t):
    sf.write(f"{OUT}/{tag}.wav", w[0], sr); print(tag, round(len(w[0]) / sr, 1), "秒，花", round(time.time() - t), "秒", flush=True)
m = load("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice")
for spk in sorted(m.get_supported_speakers()):
    torch.manual_seed(1); t = time.time()
    w, sr = m.generate_custom_voice(text=TEXT, speaker=spk, language="Chinese", instruct=INS)
    save(f"cast_cv_{spk}", w, sr, t)
del m
m = load("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign")
DESIGN = {
    "cast_vd_grandma1": ("乖孙，过来让阿骂看看。", "七十多岁的老奶奶，声音温和慈祥、略带沙哑，语速慢，语气里带着感动和一点哽咽。"),
    "cast_vd_grandma2": ("乖孙，过来让阿骂看看。", "七十岁左右的奶奶，声音柔和、有点低，说话慢慢的，满脸笑意，非常疼爱孙子。"),
    "cast_vd_boy1": ("阿骂！", "五岁左右的小男孩，声音稚嫩清脆，非常开心兴奋，远远地大声喊奶奶。"),
    "cast_vd_boy2": ("阿骂！我回来了！", "六岁左右的小男孩，声音可爱、充满活力，放学回家一进门就开心地大喊。"),
}
for tag, (text, ins) in DESIGN.items():
    torch.manual_seed(1); t = time.time()
    w, sr = m.generate_voice_design(text=text, instruct=ins, language="Chinese")
    save(tag, w, sr, t)
print("完成", flush=True)
