"""VoAI 台灣配音（app.voai.ai，2026-11-14 john 開帳號）。金鑰在 /home/john/studio/tts/.voai.env（權限 600，不要印出來）。
API：POST https://connect.voai.ai/TTS/Speech（x-api-key、x-output-format: wav）→ 24kHz 單聲道 WAV；GET /Key/Usage 查剩餘字數。
台詞直接用繁體、台灣讀音，不用同音字。"""
import json, os, sys, time, urllib.request
KEY = dict(l.strip().split("=", 1) for l in open("/home/john/studio/tts/.voai.env") if "=" in l)["VOAI_API_KEY"]
BASE = "https://connect.voai.ai"

def usage():
    req = urllib.request.Request(f"{BASE}/Key/Usage", headers={"x-api-key": KEY})
    return json.load(urllib.request.urlopen(req, timeout=30))["data"]

def speak(text, speaker, out, version="Sota+", style="預設", speed=1.0, pitch_shift=None, breath_pause=None):
    body = {"version": version, "text": text, "speaker": speaker, "style": style, "speed": speed}
    if pitch_shift is not None: body["pitch_shift"] = pitch_shift
    if breath_pause is not None: body["breath_pause"] = breath_pause
    req = urllib.request.Request(f"{BASE}/TTS/Speech", data=json.dumps(body, ensure_ascii=False).encode(),
                                 headers={"x-api-key": KEY, "x-output-format": "wav", "Content-Type": "application/json"})
    r = urllib.request.urlopen(req, timeout=120)
    if "audio" not in r.headers.get("Content-Type", ""):
        raise RuntimeError(r.read()[:300])
    open(out, "wb").write(r.read())
    return out

if __name__ == "__main__":
    O = "/mnt/hdd/studio/voice/20261114/voai"
    os.makedirs(O, exist_ok=True)
    A, B = "媽總說沒關係，可是我知道，她很想聽清楚。", "這次，換我陪她去做聽力檢查。"
    G, K = "乖孫，過來讓阿嬤看看。", "阿嬤！阿嬤！我回來了！"
    SAD = {"郁茹", "怡婷", "喬喬", "娜娜"}
    jobs = []
    for s in ["郁茹", "怡婷", "喬喬", "娜娜", "秀琴", "惠婷", "佳雯", "雅琪"]:
        jobs += [(A, s, f"d_{s}_a.wav", "Sota+", "難過" if s in SAD else "預設", 0.9),
                 (B, s, f"d_{s}_b.wav", "Sota+", "預設", 0.95)]
    jobs += [(G, s, f"g_{s}.wav", v, "預設", 0.9) for s, v in [("春枝", "Sota+"), ("美霞", "Sota+"), ("麗珠", "Classic")]]
    jobs += [(K, s, f"k_{s}.wav", "Sota+", "預設", 1.0) for s in ["子睿", "阿皮", "辰辰", "軒軒"]]
    before = usage()["current"]
    for text, spk, fn, ver, style, spd in jobs:
        if os.path.exists(f"{O}/{fn}"):
            continue
        t = time.time()
        try:
            speak(text, spk, f"{O}/{fn}", ver, style, spd)
            print(fn, ver, style, f"{time.time() - t:.1f} 秒", flush=True)
        except Exception as e:
            print(fn, "❌", e, flush=True)
    print("扣了", before - usage()["current"], "字，剩", usage()["current"], "字")
