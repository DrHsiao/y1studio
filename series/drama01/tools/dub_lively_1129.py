"""11-29 john「說話有點死氣沉沉」→ 44 句重新配音（容器 cosyvoice3:local，CPU）。
原因：11-26 初稿國語多用 Qwen Base 仿聲（照參考錄音的平穩念稿語氣），劇本「情緒」欄又大多寫「語速慢、語調平、音量低」。
做法：全部改 Fun-CosyVoice3 inference_instruct2（角色參考音檔＋每句表演指令 ACT；台語加「請用閩南話表達」），每句兩個種子；
自動挑：國語 Whisper small 驗字（CER ≤ 0.15）、說話人相似度（CAM++ 跟參考音檔）不低於舊版 −0.05、音高起伏（半音標準差）最大的那版；
台語 Whisper 認不得 → 只看長度（舊版 0.6～1.6 倍）＋相似度＋起伏。舊版（draft_1126）也當候選一起比。
容器：/voice＝draft_1126（唯讀）、/out＝lively_1129、/models＝whisper、/work＝tools
docker run --rm --name cosy3-lively --cpus=16 -e OMP_NUM_THREADS=12 -v /mnt/hdd/models/tts/hf_cache:/root/.cache/huggingface \
  -v /mnt/hdd/models/tts/hf_cache/whisper:/models:ro -v /mnt/hdd/studio/series/drama01/voice/draft_1126:/voice:ro \
  -v /mnt/hdd/studio/series/drama01/voice/lively_1129:/out -v /home/john/studio/series/drama01/tools:/work:ro cosyvoice3:local /work/dub_lively_1129.py"""
import glob
import json
import os
import re
import sys
import time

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
SEEDS = (11, 22)
MN = "请用闽南话表达，"
# 每句表演指令（11-29 重寫：不要平板念稿；店長溫暖帶笑、秀英嘴硬愛講古、許安明亮俏皮、以凡壓抑但有感情）
ACT = {
    "mt01_s01_00_mgr": "请像清晨刚开店时轻松地自言自语，慵懒但带一点笑意，语气自然有起伏",
    "mt01_s03_01_mgr": MN + "热情亲切地招呼客人，带着笑意",
    "mt01_s04_02_mgr": MN + "亲切体贴地问，语气轻快带笑",
    "mt01_s05_03_xiuying": MN + "老奶奶嘴硬地急着解释，有点心虚，说到上厕所时结巴",
    "mt01_s05_04_mgr": MN + "笑着顺着对方的话，轻松愉快",
    "mt01_s06_05_xiuying": MN + "老奶奶小声嘀咕，有点不耐烦又好笑",
    "mt01_s08_06_xiuying": MN + "老奶奶兴奋地回忆往事，越说越开心，带着得意",
    "mt01_s08_07_mgr": MN + "先笑出声，再俏皮地称赞对方",
    "mt01_s09_08_xiuying": MN + "老奶奶怀念地说，语气温暖，带着笑",
    "mt01_s10_09_xiuying": MN + "老奶奶故作不在意、有点害羞地找台阶下",
    "mt01_s11_10_mgr": MN + "温柔体贴，语气轻松带笑",
    "mt01_s12_11_mgr": "请温柔地自言自语，带着会心一笑，语气轻快不沉重",
    "mt02_s02_00_yifan": "请用年轻男生有点紧张、试探的语气说，自然有起伏，不要平板",
    "mt02_s04_01_yifan": "请用年轻男生一项一项列举、有点无奈又自嘲的语气说，自然有起伏",
    "mt02_s07_02_mgr": "请轻松随意地说，像在说很平常的小事，温暖带笑",
    "mt02_s07_03_yifan": "请用年轻男生惊讶又被打动的语气说，声音有点颤，带着感动",
    "mt02_s08_04_mgr": "请像姐姐叮咛弟弟一样说，温暖认真但轻松，重点处加重",
    "mt02_s08_05_yifan": "请用年轻男生惊讶、有点不可置信的语气轻声说",
    "mt02_s09_06_yifan": "请用年轻男生越说越感动的语气说，最后一句像松了一口气，带着笑意",
    "mt02_s10_07_yifan": "请用年轻男生有点不好意思、带着信任的语气小声说",
    "mt03_s01_00_mgr": "请用温暖轻快的语气说，像故事开场",
    "mt03_s02_01_mgr": "请热情地招呼，带着好奇，语气轻快",
    "mt03_s03_02_mgr": "请轻快利落地数着说，带一点俏皮",
    "mt03_s04_03_mgr": "请惊喜又好笑地大声说，带着笑",
    "mt03_s04_04_an": "请用年轻女生俏皮的语气说，带着笑意，语气轻快",
    "mt03_s05_05_mgr": "请边吃边满足地称赞，很开心",
    "mt03_s05_06_an": "请用年轻女生得意又俏皮的语气说，带笑",
    "mt03_s06_07_mgr": "请边学边笑，手忙脚乱，开心又懊恼",
    "mt03_s06_08_an": "请用年轻女生边笑边教、笑到说不清楚的语气说，很开心",
    "mt03_s07_09_mgr": "请夸张地自嘲，带着笑，语调上扬",
    "mt03_s07_10_an": "请用年轻女生温柔肯定的语气说，带着笑意",
    "mt03_s08_11_mgr": "请自言自语地碎念，带着关心，语气自然",
    "mt03_s09_12_an": "请用年轻女生温暖、带着小小得意和笑意的语气说",
    "mt03_s10_13_mgr": "请温暖地收尾，轻松带笑",
    "mt04_s01_00_mgr": "请像下班后放松地自言自语，有点累但带笑，尾音上扬不确定",
    "mt04_s03_01_mgr": "请边数边念，数着数着放弃，带点好笑的无奈",
    "mt04_s04_02_mgr": "请模仿老奶奶嘴硬的口气，夸张又好笑",
    "mt04_s05_03_mgr": "请温柔地回忆一个可爱的小习惯，带着笑意，语气有起伏",
    "mt04_s06_04_mgr": "请回忆时忍不住笑出来，自嘲又开心",
    "mt04_s07_05_mgr": "请边翻边随口碎碎念，语气轻快自然",
    "mt04_s08_06_mgr": "请用突然发现东西、好奇又疑惑的语气说",
    "mt04_s09_07_mgr": "请温柔怀念地说，带一点遗憾和感伤，语气有起伏不要平板",
    "mt04_s10_08_mgr": "请用突然想起来、慌张大叫的语气说，语速很快",
    "mt04_s10_09_xiuying": MN + "老奶奶着急地催促，大声",
}
J = json.load(open(f"{V}/jobs.json", encoding="utf-8"))["jobs"]
os.makedirs(f"{O}/cand", exist_ok=True)
MD = glob.glob("/root/.cache/huggingface/hub/models--FunAudioLLM--Fun-CosyVoice3-0.5B-2512/snapshots/*")[0]

# ── 1. 生成
todo = [(j, s) for j in J for s in SEEDS if not os.path.exists(f"{O}/cand/{j['id']}_s{s}.wav")]
print("要生成", len(todo), "段", flush=True)
if todo:
    cv = AutoModel(model_dir=MD)
    for j, s in todo:
        torch.manual_seed(s)
        t = time.time()
        out = list(cv.inference_instruct2(j["text"],f"You are a helpful assistant. {ACT[j['id']]}。<|endofprompt|>", f"{V}/{j['ref']}", stream=False))
        wav = torch.cat([o["tts_speech"] for o in out], dim=1)
        torchaudio.save(f"{O}/cand/{j['id']}_s{s}.wav", wav, cv.sample_rate)
        print(j["id"], s, round(wav.shape[1] / cv.sample_rate, 1), "秒，花", round(time.time() - t), "秒", flush=True)
    del cv

# ── 2. 量測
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
    f0, t = pyworld.harvest(x, 16000, f0_floor=70, f0_ceil=600, frame_period=10)
    v = f0[f0 > 0]
    return float(np.std(12 * np.log2(v / np.median(v)))) if len(v) > 20 else 0.0, len(x) / 16000


import whisper  # noqa: E402
asr = whisper.load_model("small", download_root="/models", device="cpu")
PUNCT = re.compile(r"[\s，。、！？…—～「」『』（）()：；,.!?~\-\"'【】\[\]a-z]+")


def cer(ref, hyp):
    r, h = PUNCT.sub("", ref), PUNCT.sub("", hyp)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        p, d[0] = d[0], i
        for k in range(1, len(h) + 1):
            p, d[k] = d[k], min(d[k] + 1, d[k - 1] + 1, p + (r[i - 1] != h[k - 1]))
    return d[len(h)] / max(1, len(r))


res = {}
for j in J:
    ref_e = spk(f"{V}/{j['ref']}")
    old = f"{V}/{j['id']}.wav"
    cands = {"old": old, **{f"s{s}": f"{O}/cand/{j['id']}_s{s}.wav" for s in SEEDS}}
    old_dur = f0_st(old)[1]
    row = {}
    for k, p in cands.items():
        st, dur = f0_st(p)
        sim = float(spk(p) @ ref_e)
        c = None
        if j["lang"] != "台語":
            hyp = asr.transcribe(p, language="zh", initial_prompt="以下是普通话的句子。", fp16=False)["text"]
            c = cer(re.sub(r"\[[a-z]+\]|<[^>]+>", "", j["text"]), hyp)
        row[k] = {"st": round(st, 2), "dur": round(dur, 2), "sim": round(sim, 3), "cer": None if c is None else round(c, 3)}
    ok = [k for k in ("s11", "s22") if (row[k]["cer"] is None or row[k]["cer"] <= 0.15)
          and row[k]["sim"] >= row["old"]["sim"] - 0.05 and 0.6 <= row[k]["dur"] / old_dur <= 1.6]
    pick = max(ok, key=lambda k: (row[k]["st"], row[k]["sim"])) if ok else "old"
    res[j["id"]] = {"pick": pick, **row}
    src = cands[pick]
    torchaudio.save(f"{O}/{j['id']}.wav", *torchaudio.load(src))
    print(j["id"], "→", pick, json.dumps(row, ensure_ascii=False), flush=True)
json.dump(res, open(f"{O}/picks.json", "w"), ensure_ascii=False, indent=1)
# animatic 要 jobs.json（同一份）
json.dump({"jobs": J}, open(f"{O}/jobs.json", "w"), ensure_ascii=False, indent=1)
print("完成；用新版", sum(r["pick"] != "old" for r in res.values()), "／", len(res), "句", flush=True)
