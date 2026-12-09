"""許安聲音候選（john 11-15：「許安說話用一般口音」）。VoiceDesign 三種方向 × 兩句（輕鬆、溫柔），CPU 8 執行緒、nice 19。
送模型一律簡體；指令用逐項格式（不寫「平順」）。"""
import time, soundfile as sf, torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(8)
OUT = "/mnt/hdd/studio/voice/20261115"
BASE = "性别: 女。年龄: 二十七岁。口音: 台湾腔国语，不卷舌，没有儿化音。"
DESIGNS = {
    "an_A": BASE + "音高: 中等偏高。音色质感: 明亮清澈。性格: 开朗爽朗、独立有主见，笑起来很有感染力。",
    "an_B": BASE + "音高: 中等。音色质感: 温柔干净、略带气声。性格: 沉稳体贴、安静但很有自信。",
    "an_C": BASE + "音高: 中等偏高。音色质感: 清亮有弹性。性格: 活泼俏皮、说话利落，带一点调皮的笑意。",
}
LINES = [("1", "安心早餐嘛，就这个水准。", "情绪: 轻松自夸、不骄傲。语速: 正常。语调: 微微上扬。音量: 中等。"),
         ("2", "对，就是那个感觉。很好。", "情绪: 温柔肯定。语速: 平缓。语调: 稳中微扬。音量: 轻柔。")]
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
for tag, design in DESIGNS.items():
    for k, text, emo in LINES:
        torch.manual_seed(1); t = time.time()
        w, sr = m.generate_voice_design(text=text, language="Chinese", instruct=design + emo)
        sf.write(f"{OUT}/{tag}_{k}.wav", w[0], sr)
        print(f"{tag}_{k}", round(len(w[0]) / sr, 1), "秒，花", round(time.time() - t), "秒", flush=True)
