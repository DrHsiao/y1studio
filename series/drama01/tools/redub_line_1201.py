"""12-01 單句重配（john：「客群對象為老人，不要提『鬼』」→ mt01 s06 秀英內心「鬼朋友呢」改「說好的朋友咧」）。
跟 dub_lively_1129 同做法：CosyVoice3 instruct2＋表演指令，種子 11／22／33，挑「長度 0.6～1.6 倍、相似度 ≥ 舊版−0.05」裡音高起伏最大的。
容器：同 dub_lively_1129（/voice＝draft_1126 唯讀、/out＝lively_1129）；參數＝句子 id（jobs.json 已改好新文字）。"""
import glob
import json
import os
import shutil
import sys

sys.path.insert(0, "/cosyvoice")
sys.path.insert(0, "/cosyvoice/third_party/Matcha-TTS")
import numpy as np  # noqa: E402
import onnxruntime  # noqa: E402
import pyworld  # noqa: E402
import torch  # noqa: E402
import torchaudio  # noqa: E402
import torchaudio.compliance.kaldi as kaldi  # noqa: E402

torch.set_num_threads(12)
from cosyvoice.cli.cosyvoice import AutoModel  # noqa: E402

V, O = "/voice", "/out"
ACT = {"mt01_s06_05_xiuying": "请用闽南话表达，老奶奶小声嘀咕，有点不耐烦又好笑"}
MD = glob.glob("/root/.cache/huggingface/hub/models--FunAudioLLM--Fun-CosyVoice3-0.5B-2512/snapshots/*")[0]
J = {j["id"]: j for j in json.load(open(f"{O}/jobs.json", encoding="utf-8"))["jobs"]}
sess = onnxruntime.InferenceSession(f"{MD}/campplus.onnx", providers=["CPUExecutionProvider"])


def load16(p):
    w, sr = torchaudio.load(p)
    w = w.mean(0, keepdim=True)
    return torchaudio.functional.resample(w, sr, 16000) if sr != 16000 else w


def spk(p):
    f = kaldi.fbank(load16(p), num_mel_bins=80, dither=0, sample_frequency=16000)
    f = f - f.mean(dim=0, keepdim=True)
    e = sess.run(None, {sess.get_inputs()[0].name: f.unsqueeze(0).numpy()})[0].flatten()
    return e / np.linalg.norm(e)


def f0_st(p):
    x = load16(p).squeeze(0).double().numpy()
    f0, _ = pyworld.harvest(x, 16000, f0_floor=70, f0_ceil=600, frame_period=10)
    v = f0[f0 > 0]
    return (float(np.std(12 * np.log2(v / np.median(v)))) if len(v) > 20 else 0.0), len(x) / 16000


cv = AutoModel(model_dir=MD)
os.makedirs(f"{O}/cand1201", exist_ok=True)
for jid in sys.argv[1:]:
    j = J[jid]
    ref = f"{V}/{j['ref']}"
    ref_e = spk(ref)
    old = f"{V}/{jid}.wav"
    o_st, o_dur = f0_st(old)
    o_sim = float(spk(old) @ ref_e)
    rows = {}
    for s in (11, 22, 33):
        torch.manual_seed(s)
        out = list(cv.inference_instruct2(j["text"], f"You are a helpful assistant. {ACT[jid]}。<|endofprompt|>", ref, stream=False))
        p = f"{O}/cand1201/{jid}_s{s}.wav"
        torchaudio.save(p, torch.cat([o["tts_speech"] for o in out], dim=1), cv.sample_rate)
        st, dur = f0_st(p)
        rows[s] = {"st": round(st, 2), "dur": round(dur, 2), "sim": round(float(spk(p) @ ref_e), 3), "p": p}
        print(jid, s, rows[s], flush=True)
    ok = [s for s, r in rows.items() if 0.6 <= r["dur"] / o_dur <= 1.6 and r["sim"] >= o_sim - 0.05]
    pick = max(ok or rows, key=lambda s: (rows[s]["st"], rows[s]["sim"]))
    if os.path.exists(f"{O}/{jid}.wav") and not os.path.exists(f"{O}/{jid}.wav.bak-1201"):
        shutil.copy2(f"{O}/{jid}.wav", f"{O}/{jid}.wav.bak-1201")
    shutil.copy2(rows[pick]["p"], f"{O}/{jid}.wav")
    print(jid, "→ 種子", pick, "（舊版長度", round(o_dur, 2), "相似", round(o_sim, 3), "）", flush=True)
