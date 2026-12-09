"""BreezyVoice 批次試聽（容器內跑，CPU）。參考聲音＝Qwen3-TTS 用文字描述做出的角色聲音。"""
import glob, os, sys, time
sys.path.insert(0, "/breezyvoice")
import onnxruntime as _ort                      # g2pw 沒指定 providers，GPU 版 ORT 會拒絕 → 預設用 CPU
_IS = _ort.InferenceSession
class _CPUSession(_IS):
    def __init__(self, *a, **k):
        k.setdefault("providers", ["CPUExecutionProvider"])
        super().__init__(*a, **k)
_ort.InferenceSession = _CPUSession
os.chdir("/breezyvoice")
from single_inference import CustomCosyVoice, single_inference
from g2pw import G2PWConverter

V = "/voice"
MODEL = glob.glob("/root/.cache/huggingface/hub/models--MediaTek-Research--BreezyVoice-300M/snapshots/*")[0]
REF = {   # 參考音檔：同一角色在 Qwen 念過的句子（附逐字稿）
    "n1": ("qwen_n1_a_s1.wav", "媽總說沒關係，可是我知道，她很想聽清楚。"),
    "n2": ("qwen_n2_a_s1.wav", "媽總說沒關係，可是我知道，她很想聽清楚。"),
    "boy": ("qwen_boy_chk_s1.wav", "阿嬤，星期六我和妳一起去，順便把垃圾拿去倒。"),
}
LINES = {  # 「嬤」強制念 ㄇㄚˊ；其他字讓模型自己判斷（看它台灣讀音準不準）
    "a": "媽總說沒關係，可是我知道，她很想聽清楚。",
    "b": "這次，換我陪她去做聽力檢查。",
    "chk": "阿嬤[:ㄇㄚ2]，星期六我和妳一起去，順便把垃圾拿去倒。",
    "ama": "阿嬤[:ㄇㄚ2]！",
}
PLAN = [("n1", "a"), ("n1", "b"), ("n1", "chk"), ("n2", "a"), ("n2", "b"), ("n2", "chk"), ("boy", "ama"), ("boy", "chk")]
t0 = time.time()
cv = CustomCosyVoice(MODEL)
conv = G2PWConverter()
print(f"載入 {time.time()-t0:.0f} 秒", flush=True)
for v, l in reversed(PLAN):
    out = f"{V}/breezy_{v}_{l}.wav"
    if os.path.exists(out):
        continue
    t = time.time()
    ref, ref_text = REF[v]
    single_inference(f"{V}/{ref}", LINES[l], out, cv, conv, ref_text)
    print(f"{os.path.basename(out)} 花 {time.time()-t:.0f} 秒", flush=True)
print("完成", flush=True)
