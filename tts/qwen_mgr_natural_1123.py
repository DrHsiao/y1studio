"""11-23 20:1x john：「店長聲音還是有點像讀稿，再自然一點」。
原因推測：參考片段是照稿念的（語調被一起學走）＋台詞是書面句＋1.1 倍速。試四種（Qwen3-TTS Base 仿聲，CPU）：
  q1 台詞改口語、不加速（參考＝「今天的天氣還不錯…」）
  q2 參考改「你今天吃早餐了嗎？…」（對人說話）
  q3 只學音色（x_vector_only_mode，語調交給模型）
  q4 參考拉長到前 36 秒（三句、語調變化多）
參考＝11-18 店長本人錄音（去迴音版），只當仿聲參考、不公開。"""
import os, time, sys
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

OUT = "/mnt/hdd/studio/voice/20261123/natural"
SRC = "/home/john/studio/misc/店長聲音_1118/3_去迴音增強.wav"
torch.set_num_threads(int(sys.argv[1]) if len(sys.argv) > 1 else 16)
LINES = {"open": "嗨，大家好，我是睿聲中正門市的驗配師。今天想跟大家聊聊，家裡長輩不太想戴助聽器的時候，他心裡其實在想什麼，我們又可以怎麼陪他。",
         "close": "如果聽力或助聽器有什麼問題，都歡迎來門市找我們聊聊喔。"}
SEG = {"sun": ((13.0, 21.0), "今天的天氣還不錯，陽光從窗戶照進來，感覺非常舒服。"),
       "eat": ((36.0, 49.0), "你今天吃早餐了嗎？如果還沒有，請記得先吃東西，不要讓自己餓著肚子工作。"),
       "long": ((0.0, 36.0), "大家好，今天是個非常普通的日子。早上起床之後，我先喝了一杯溫開水，然後準備早餐。今天的天氣還不錯，陽光從窗戶照進來，感覺非常舒服。"
                             "其實生活中有很多事情值得我們慢慢觀察。有時候一件看起來很簡單的小事，也可能帶給我們不同的想法。")}
VAR = [("q1", "sun", False), ("q2", "eat", False), ("q3", "sun", True), ("q4", "long", False)]
y, sr = sf.read(SRC)
if y.ndim > 1:
    y = y.mean(axis=1)
refs = {}
for k, ((a, b), _) in SEG.items():
    refs[k] = f"{OUT}/ref_{k}.wav"
    sf.write(refs[k], y[int(a * sr):int(b * sr)], sr)
m = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base", local_files_only=True), device_map="cpu", dtype=torch.float32)
for tag, seg, xv in VAR:
    prompt = m.create_voice_clone_prompt(ref_audio=refs[seg], ref_text=SEG[seg][1], x_vector_only_mode=xv)
    for k, text in LINES.items():
        out = f"{OUT}/{tag}_{k}.wav"
        if os.path.exists(out):
            continue
        torch.manual_seed(7); t = time.time()
        wavs, osr = m.generate_voice_clone(text=text, language="Chinese", voice_clone_prompt=prompt)
        sf.write(out, wavs[0], osr)
        print(f"{tag}_{k} {len(wavs[0]) / osr:.1f} 秒（花 {time.time() - t:.0f} 秒）", flush=True)
