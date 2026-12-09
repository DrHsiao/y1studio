"""口音測試：參考聲音用 BreezyVoice 內附的台灣語者範例 data/example.wav（僅測試，不放成片）。"""
import os, sys, time
sys.path.insert(0, "/breezyvoice"); os.chdir("/breezyvoice")
import onnxruntime as _ort
_IS = _ort.InferenceSession
class _CPU(_IS):
    def __init__(self, *a, **k):
        k.setdefault("providers", ["CPUExecutionProvider"]); super().__init__(*a, **k)
_ort.InferenceSession = _CPU
import glob
from single_inference import CustomCosyVoice, single_inference
from g2pw import G2PWConverter
REF_TEXT = "在密碼學中，加密是將明文資訊改變為難以讀取的密文內容，使之不可讀的方法。只有擁有解密方法的對象，經由解密過程，才能將密文還原為正常可讀的內容。"
LINES = {"a": "媽總說沒關係，可是我知道，她很想聽清楚。", "b": "這次，換我陪她去做聽力檢查。",
         "chk": "阿嬤[:ㄇㄚ2]，星期六我和妳一起去，順便把垃圾拿去倒。"}
l = sys.argv[1]
cv = CustomCosyVoice(glob.glob("/root/.cache/huggingface/hub/models--MediaTek-Research--BreezyVoice-300M/snapshots/*")[0])
t = time.time()
single_inference("/breezyvoice/data/example.wav", LINES[l], f"/voice/tw_ref_{l}.wav", cv, G2PWConverter(), REF_TEXT)
print(l, "花", round(time.time() - t), "秒", flush=True)
