"""john 11-14：「阿嬤」送「嗄罵」、「阿公」送「嗄公」，嗄念ㄚˊ。用逐項格式角色卡（同 qwen_structured.py）。"""
import time, soundfile as sf, torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(8)
OUT = "/mnt/hdd/studio/voice/20261114"
def fmt(d): return "\n".join(f"{k}: {v}." for k, v in d.items())
CARD = {
    "grandma": {"性别": "女性声音，七十多岁的老奶奶", "音高": "中低音区，略带沙哑", "音色质感": "温和慈祥，有岁月感",
                "口音": "台湾腔国语，不卷舌，没有儿化音", "性格": "慈祥疼爱孙子", "清晰度": "吐字清楚但慢", "流畅度": "说话慢慢的，略有停顿"},
    "boy": {"性别": "男童声音，五六岁", "音高": "偏高，清脆响亮", "音色质感": "稚嫩明亮",
            "口音": "台湾腔国语，不卷舌", "性格": "活泼黏人", "清晰度": "童声但吐字清楚", "流畅度": "流畅"},
}
JOBS = [
    ("boy", "ga_boy_ama", "嗄骂！嗄骂！我回来了！", {"情绪": "兴奋雀跃", "语速": "快", "语调": "上扬活泼", "音量": "大声呼喊"}),
    ("boy", "ga_boy_agong", "嗄公！嗄公！我回来了！", {"情绪": "兴奋雀跃", "语速": "快", "语调": "上扬活泼", "音量": "大声呼喊"}),
    ("grandma", "ga_grandma", "乖孙，过来让嗄骂看看。", {"情绪": "感动又欢喜，眼眶泛泪", "语速": "慢", "语调": "柔和，句尾上扬", "音量": "正常"}),
]
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
for role, tag, text, style in JOBS:
    for seed in (1, 2):
        torch.manual_seed(seed); t = time.time()
        w, sr = m.generate_voice_design(text=text, instruct=fmt({**CARD[role], **style}), language="Chinese")
        sf.write(f"{OUT}/{tag}_s{seed}.wav", w[0], sr)
        print(f"{tag}_s{seed}", round(len(w[0]) / sr, 1), "秒，花", round(time.time() - t), "秒", flush=True)
