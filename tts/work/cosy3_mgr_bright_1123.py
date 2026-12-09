"""11-23 CosyVoice 3 instruct2：店長本人聲音（11-18 錄音去迴音版，只當參考）＋「開朗」語氣指令。CPU。"""
import glob, os, sys, time
sys.path.insert(0, "/cosyvoice"); sys.path.insert(0, "/cosyvoice/third_party/Matcha-TTS")
import torch, torchaudio
torch.set_num_threads(12)
from cosyvoice.cli.cosyvoice import AutoModel
M = glob.glob("/root/.cache/huggingface/hub/models--FunAudioLLM--Fun-CosyVoice3-0.5B-2512/snapshots/*")[0]
V = "/voice"
cv = AutoModel(model_dir=M)
SYS = "You are a helpful assistant. "
INS = {"bright": SYS + "请用开朗、亲切、充满活力的语气说。<|endofprompt|>",
       "smile": SYS + "请用温暖、带着笑意、轻快的语气说。<|endofprompt|>"}
LINES = {"intro": "大家好！我是睿声中正门市的验配师！", "outro": "听力或助听器有问题，欢迎来门市找我们聊聊喔！"}
for ref in ("sun", "eat"):
    pw = f"{V}/ref_{ref}.wav"
    for it, ins in INS.items():
        for k, text in LINES.items():
            out = f"{V}/c_{ref}_{it}_{k}.wav"
            if os.path.exists(out):
                continue
            t = time.time()
            o = list(cv.inference_instruct2(text, ins, pw, stream=False))
            wav = torch.cat([x["tts_speech"] for x in o], dim=1)
            torchaudio.save(out, wav, cv.sample_rate)
            print(os.path.basename(out), round(wav.shape[1] / cv.sample_rate, 1), "秒，花", round(time.time() - t), "秒", flush=True)
