"""第四輪：情感（john：「Acoustic Attribute Control 裡面的試聽檔都有感情，我們的好像完全沒有」）。
原因：先前指令寫「語氣溫柔、平順自然」＝要它念平；而且指令／台詞用繁體，官方範例是簡體。
這輪：台詞與指令都用簡體（念法相同，字幕仍顯示繁體），每句給具體情緒。CPU、8 執行緒。"""
import time, soundfile as sf, torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(8)
OUT = "/mnt/hdd/studio/voice/20261114"
LINES = {
    "a": ("妈总说没关系，可是我知道，她很想听清楚。",
          "带着心疼和不舍，声音微微哽咽，语速放慢，说到“她很想听清楚”时语气更轻、更柔，像是忍着眼泪对自己说。"),
    "b": ("这次，换我陪她去做听力检查。",
          "深吸一口气后，语气温柔而坚定，带着一点释怀和淡淡的笑意，像是终于下定决心。"),
}
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", local_files_only=True),
                                  device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
for spk in ("serena", "vivian"):
    for l, (text, ins) in LINES.items():
        for seed in (1, 2):
            torch.manual_seed(seed); t = time.time()
            w, sr = m.generate_custom_voice(text=text, speaker=spk, language="Chinese", instruct=ins)
            f = f"{OUT}/qwen4_{spk}_{l}_s{seed}.wav"
            sf.write(f, w[0], sr)
            print(f.split('/')[-1], round(len(w[0]) / sr, 1), "秒，花", round(time.time() - t), "秒", flush=True)
