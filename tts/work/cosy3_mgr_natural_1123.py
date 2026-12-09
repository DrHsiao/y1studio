"""11-23 CosyVoice 3：店長本人聲音（只當參考）＋「自然聊天」語氣指令。CPU。"""
import glob, os, sys, time
sys.path.insert(0, "/cosyvoice"); sys.path.insert(0, "/cosyvoice/third_party/Matcha-TTS")
import torch, torchaudio
torch.set_num_threads(12)
from cosyvoice.cli.cosyvoice import AutoModel
M = glob.glob("/root/.cache/huggingface/hub/models--FunAudioLLM--Fun-CosyVoice3-0.5B-2512/snapshots/*")[0]
cv = AutoModel(model_dir=M)
INS = "You are a helpful assistant. 请用自然、放松、像在门市跟熟客聊天的口吻说，不要像在念稿。<|endofprompt|>"
LINES = {"open": "嗨，大家好，我是睿声中正门市的验配师。今天想跟大家聊聊，家里长辈不太想戴助听器的时候，他心里其实在想什么，我们又可以怎么陪他。",
         "close": "如果听力或助听器有什么问题，都欢迎来门市找我们聊聊喔。"}
for k, text in LINES.items():
    out = f"/voice/c5_{k}.wav"
    if os.path.exists(out):
        continue
    t = time.time()
    o = list(cv.inference_instruct2(text, INS, "/voice/ref_eat.wav", stream=False))
    wav = torch.cat([x["tts_speech"] for x in o], dim=1)
    torchaudio.save(out, wav, cv.sample_rate)
    print(os.path.basename(out), round(wav.shape[1] / cv.sample_rate, 1), "秒，花", round(time.time() - t), "秒", flush=True)
