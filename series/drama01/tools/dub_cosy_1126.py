"""11-26 配音初稿：jobs.json 裡 engine=cosy 的句子 → Fun-CosyVoice3（容器 cosyvoice3:local，CPU）。
台語＝inference_instruct2（閩南話指令＋角色參考音檔）；國語＝inference_cross_lingual（保留 [laughter][breath]、<strong>）。
用法（容器內 /voice＝draft_1126、/work＝tools）：
docker run --rm --name cosy3-dub --cpus=16 -e OMP_NUM_THREADS=12 -v /mnt/hdd/models/tts/hf_cache:/root/.cache/huggingface \
  -v /mnt/hdd/studio/series/drama01/voice/draft_1126:/voice -v /home/john/studio/series/drama01/tools:/work cosyvoice3:local /work/dub_cosy_1126.py"""
import glob
import json
import os
import sys
import time

sys.path.insert(0, "/cosyvoice")
sys.path.insert(0, "/cosyvoice/third_party/Matcha-TTS")
import torch  # noqa: E402
import torchaudio  # noqa: E402

torch.set_num_threads(12)
from cosyvoice.cli.cosyvoice import AutoModel  # noqa: E402

V = "/voice"
J = json.load(open(f"{V}/jobs.json", encoding="utf-8"))
todo = [j for j in J["jobs"] if j["engine"] == "cosy" and not os.path.exists(f"{V}/{j['id']}.wav")]
print("要做", len(todo), "句", flush=True)
PFX = "You are a helpful assistant.<|endofprompt|>"
MINNAN = "You are a helpful assistant. 请用闽南话表达。<|endofprompt|>"
if todo:
    cv = AutoModel(model_dir=glob.glob("/root/.cache/huggingface/hub/models--FunAudioLLM--Fun-CosyVoice3-0.5B-2512/snapshots/*")[0])
    for j in todo:
        torch.manual_seed(int(os.environ.get("SEED", "0")) or int(time.time()))
        t = time.time()
        ref = f"{V}/{j['ref']}"
        if j["mode"] == "minnan":
            out = list(cv.inference_instruct2(j["text"], MINNAN, ref, stream=False))
        else:
            out = list(cv.inference_cross_lingual(PFX + j["text"], ref, stream=False))
        wav = torch.cat([o["tts_speech"] for o in out], dim=1)
        torchaudio.save(f"{V}/{j['id']}.wav", wav, cv.sample_rate)
        print(j["id"], round(wav.shape[1] / cv.sample_rate, 1), "秒，花", round(time.time() - t), "秒", flush=True)
print("cosy 完成", flush=True)
