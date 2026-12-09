"""陳以凡聲音候選（john 11-15：「以凡也做幾個候選」）。32 歲錄音師、內向、完美主義、左耳突發性聽損瞞著老闆。
VoiceDesign 三種方向 × 兩句（mt02），CPU 8 執行緒、nice 19；送模型一律簡體，指令逐項格式。"""
import time, soundfile as sf, torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(8)
OUT = "/mnt/hdd/studio/voice/20261115"
BASE = "性别: 男。年龄: 三十二岁。口音: 台湾腔国语，不卷舌，没有儿化音。"
DESIGNS = {
    "yifan_A": BASE + "音高: 中低。音色质感: 温和干净、略带磁性。性格: 内向安静、说话克制、习惯先想清楚再开口。",
    "yifan_B": BASE + "音高: 中等。音色质感: 清淡偏薄、带一点疲惫感。性格: 完美主义、紧绷、习惯把情绪压住。",
    "yifan_C": BASE + "音高: 中低。音色质感: 低沉温暖、带一点气声。性格: 内敛温柔、话不多但很真诚。",
}
LINES = [("1", "这件事，先别跟别人说。", "情绪: 脆弱但不设防。语速: 慢。语调: 句尾下沉。音量: 很低。"),
         ("2", "她说当天就回去的时候没有看我。她看的是手里那颗耳模。",
          "情绪: 安静观察，带一丝不可置信。语速: 中等偏慢。语调: 平稳。音量: 偏低。")]
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
for tag, design in DESIGNS.items():
    for k, text, emo in LINES:
        torch.manual_seed(1); t = time.time()
        w, sr = m.generate_voice_design(text=text, language="Chinese", instruct=design + emo)
        sf.write(f"{OUT}/{tag}_{k}.wav", w[0], sr)
        print(f"{tag}_{k}", round(len(w[0]) / sr, 1), "秒，花", round(time.time() - t), "秒", flush=True)
