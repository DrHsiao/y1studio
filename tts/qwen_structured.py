"""逐項格式（john 11-14 貼了官方示範的「性别/音高/语速/…」格式）：角色卡固定＋每句的情緒語速語調音量。
送模型的文字一律簡體；阿嬤送「阿骂」音。"""
import time, soundfile as sf, torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(8)
OUT = "/mnt/hdd/studio/voice/20261114"
def fmt(d):
    return "\n".join(f"{k}: {v}." for k, v in d.items())
CARD = {   # 角色卡：整支片固定
    "daughter": {"性别": "女性声音", "音高": "女性中音区，语调自然", "音色质感": "温暖柔和，略带磁性",
                 "口音": "台湾腔国语，不卷舌，没有儿化音，咬字轻柔", "性格": "温柔体贴，孝顺", "清晰度": "吐字清楚自然", "流畅度": "表达流畅"},
    "grandma": {"性别": "女性声音，七十多岁的老奶奶", "音高": "中低音区，略带沙哑", "音色质感": "温和慈祥，有岁月感",
                "口音": "台湾腔国语，不卷舌，没有儿化音", "性格": "慈祥疼爱孙子", "清晰度": "吐字清楚但慢", "流畅度": "说话慢慢的，略有停顿"},
    "boy": {"性别": "男童声音，五六岁", "音高": "偏高，清脆响亮", "音色质感": "稚嫩明亮",
            "口音": "台湾腔国语，不卷舌", "性格": "活泼黏人", "清晰度": "童声但吐字清楚", "流畅度": "流畅"},
}
LINES = [   # (角色, 檔名, 台詞, 這句的情緒語速語調音量)
    ("daughter", "a", "妈总说没关系，可是我知道，她很想听清楚。",
     {"情绪": "心疼不舍，微微哽咽，像忍着眼泪", "语速": "偏慢，句尾放轻", "语调": "平稳下沉，说到“她很想听清楚”时更轻柔", "音量": "轻声"}),
    ("daughter", "b", "这次，换我陪她去做听力检查。",
     {"情绪": "温柔而坚定，带一点释怀和笑意", "语速": "适中，“这次”后稍停", "语调": "先沉后扬，收尾温暖", "音量": "正常偏轻"}),
    ("grandma", "g", "乖孙，过来让阿骂看看。",
     {"情绪": "感动又欢喜，眼眶泛泪", "语速": "慢", "语调": "柔和，句尾上扬", "音量": "正常"}),
    ("boy", "ama", "阿骂！阿骂！我回来了！",
     {"情绪": "兴奋雀跃", "语速": "快", "语调": "上扬活泼", "音量": "大声呼喊"}),
]
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
for role, key, text, style in LINES:
    ins = fmt({**CARD[role], **style})
    for seed in (1, 2):
        torch.manual_seed(seed); t = time.time()
        w, sr = m.generate_voice_design(text=text, instruct=ins, language="Chinese")
        sf.write(f"{OUT}/st_{role}_{key}_s{seed}.wav", w[0], sr)
        print(f"st_{role}_{key}_s{seed}", round(len(w[0]) / sr, 1), "秒，花", round(time.time() - t), "秒", flush=True)
del m
# Serena：預設聲音只吃「怎麼念」那幾項
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
for role, key, text, style in LINES[:2]:
    torch.manual_seed(1); t = time.time()
    w, sr = m.generate_custom_voice(text=text, speaker="serena", language="Chinese", instruct=fmt(style))
    sf.write(f"{OUT}/st_serena_{key}_s1.wav", w[0], sr)
    print(f"st_serena_{key}_s1", round(len(w[0]) / sr, 1), "秒，花", round(time.time() - t), "秒", flush=True)
print("完成", flush=True)
