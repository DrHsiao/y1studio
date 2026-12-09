"""CosyVoice 3 試聽（CPU）：台語指令、拼音指定讀音、笑聲標記。參考聲音＝john 選定的 Qwen 聲音樣本。"""
import glob, os, sys, time
sys.path.insert(0, "/cosyvoice"); sys.path.insert(0, "/cosyvoice/third_party/Matcha-TTS")
import torch, torchaudio
torch.set_num_threads(12)
from cosyvoice.cli.cosyvoice import AutoModel
M = glob.glob("/root/.cache/huggingface/hub/models--FunAudioLLM--Fun-CosyVoice3-0.5B-2512/snapshots/*")[0]
V = "/voice"
t = time.time(); cv = AutoModel(model_dir=M); print("載入", round(time.time() - t), "秒", flush=True)
G = (f"{V}/cast_vd_grandma2.wav", "乖孙，过来让阿骂看看。")      # 描述阿嬤
S = (f"{V}/qwen4_serena_a_s1.wav", "妈总说没关系，可是我知道，她很想听清楚。")  # Serena
SYS = "You are a helpful assistant. "
JOBS = [
    ("c3_minnan_1", "instruct2", "阿孫，來予阿嬤看覓，你今仔日有乖無？", SYS + "请用闽南话表达。<|endofprompt|>", G),
    ("c3_minnan_2", "instruct2", "我無啥物代誌啦，是阮查某囝硬欲𤆬我來的。", SYS + "请用闽南话表达。<|endofprompt|>", G),
    ("c3_pinyin", "zero_shot", "阿[m][à]，我回来了！今天学校好好玩！", None, G),
    ("c3_laugh", "cross", "你看你，比得像在赶苍蝇[laughter]，再来一次，慢慢来。", None, S),
    ("c3_breath", "cross", "[breath]这次，[breath]换我陪她去做听力检查。", None, S),
]
PFX = "You are a helpful assistant.<|endofprompt|>"     # CosyVoice 3 規定的開頭（官方 example.py）
for tag, mode, text, ins, (pw, pt) in JOBS:
    if os.path.exists(f"{V}/{tag}.wav"):
        continue
    t = time.time()
    if mode == "instruct2":
        out = list(cv.inference_instruct2(text, ins, pw, stream=False))
    elif mode == "cross":
        out = list(cv.inference_cross_lingual(PFX + text, pw, stream=False))
    else:
        out = list(cv.inference_zero_shot(text, PFX + pt, pw, stream=False))
    wav = torch.cat([o["tts_speech"] for o in out], dim=1)
    torchaudio.save(f"{V}/{tag}.wav", wav, cv.sample_rate)
    print(tag, round(wav.shape[1] / cv.sample_rate, 1), "秒，花", round(time.time() - t), "秒", flush=True)
