"""店長本人聲音仿聲（11-23 john 選 A 版；之後「再自然一點」的設定改 assets/presenter/voice.json）。
參考＝11-18 店長本人錄音（studio/misc/店長聲音_1118，只當參考、不公開）。Qwen3-TTS 1.7B Base、CPU。
用法（venv_qwentts）：mgr_tts.py <輸出 48k wav> <台詞>；同一句台詞＋同一份設定做過就直接用（檔名旁 .json 記雜湊）。"""
import hashlib, json, os, subprocess, sys, time
import soundfile as sf
import torch
import imageio_ffmpeg

ROOT = "/home/john/studio/knowledge"
CFG = json.load(open(os.environ.get("MGR_VOICE_CFG", f"{ROOT}/assets/presenter/voice.json")))
out, text = sys.argv[1], sys.argv[2].strip()
key = hashlib.sha1(json.dumps([CFG, text], ensure_ascii=False).encode()).hexdigest()[:12]
meta = out + ".json"
if os.path.exists(out) and os.path.exists(meta) and json.load(open(meta)).get("key") == key:
    print("沿用", out); sys.exit(0)
torch.set_num_threads(int(os.environ.get("MGR_TTS_THREADS", 16)))
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
y, sr = sf.read(CFG["ref_wav"])
if y.ndim > 1:
    y = y.mean(axis=1)
a, b = CFG["ref_seg"]
ref = out + ".ref.wav"
sf.write(ref, y[int(a * sr):int(b * sr)], sr)
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base", local_files_only=True), device_map="cpu", dtype=torch.float32)
prompt = m.create_voice_clone_prompt(ref_audio=ref, ref_text=CFG["ref_text"], x_vector_only_mode=bool(CFG.get("xvec")))
# 11-24：#45 有一次停不下來（655 秒、CPU 跑 3.8 小時）→ 限制最多生成的長度（12Hz：每秒 12 個 token），太長或太短就換種子重做
chars = len([c for c in text if c.strip() and c not in "，。、；：！？「」…—,.!?"])
expect = chars / 4.2                                       # 台灣國語約每秒 4～5 字
cap = int(12 * max(8.0, expect * 2.2))
t = time.time()
for k, seed in enumerate([int(CFG.get("seed", 7)), 11, 23, 37]):
    torch.manual_seed(seed)
    wavs, osr = m.generate_voice_clone(text=text, language="Chinese", voice_clone_prompt=prompt, max_new_tokens=cap)
    dur = len(wavs[0]) / osr
    if 0.55 * expect <= dur <= 1.9 * expect:
        break
    print(f"第 {k + 1} 次長度不對（{dur:.1f} 秒，預估 {expect:.1f} 秒），換種子重做", flush=True)
else:
    sys.exit(f"店長配音四次都不對：{text}")
raw = out + ".raw.wav"
sf.write(raw, wavs[0], osr)
FF = imageio_ffmpeg.get_ffmpeg_exe()
af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,"
      "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse")
if float(CFG.get("tempo", 1.0)) != 1.0:
    af += f",atempo={CFG['tempo']}"
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-af", af, "-ar", "48000", out], check=True)
for f in (raw, ref):
    os.remove(f)
json.dump({"key": key, "text": text, "cfg": CFG}, open(meta, "w"), ensure_ascii=False)
print(f"店長配音 {len(wavs[0]) / osr:.1f} 秒（花 {time.time() - t:.0f} 秒）→ {out}")
