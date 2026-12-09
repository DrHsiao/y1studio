"""11-29 版（從 animatic_1126 複製）：配音資料夾可換（VO）、台詞間隔收緊、長鏡頭多段動態接起來、動態比鏡頭短時先放慢到 1.3 倍再停最後一格、片頭不寫「初稿」。
原說明——11-26 動態分鏡（animatic）：定稿劇照／動態＋配音初稿＋字幕 → 每集一支 mp4，給 john 看「分鏡＋配音」接起來的感覺。
- 鏡頭秒數＝mtNN.json 的「秒」，voice.json「鏡頭秒數調整」優先；配音放不下就把那一鏡拉長（配音前留 0.5 秒、句間 0.35 秒、句尾留 0.7 秒）。
- 畫面：有動態（clips/mtNN/sNN.mp4）就用動態，比鏡頭短就停在最後一格；沒有就用定稿劇照做很慢的推近（1.00→1.04）。
- 字幕：國語＝台詞原字（拿掉 [breath] 等標記）；台語＝字幕欄（國語翻譯）；每行 ≤18 字、最多兩行，太長就分段輪播。
- 第一格就有片名（FB／LINE 分享用第一格當縮圖）。
- 沒有配樂、環境音（初稿只看分鏡和配音）。
用法：/home/john/studio/venv_audio/bin/python animatic_1126.py [mt01 …]"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import resample_poly

EP = "/home/john/studio/series/drama01/episodes/mini"
A = "/mnt/hdd/studio/series/drama01"
VO = os.environ.get("DRAMA_VO", f"{A}/voice/lively_1129")
OUT = os.environ.get("DRAMA_OUT", f"{A}/edits/final_1129/pic")
FF = "/home/john/studio/venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
W, H, FPS, SR = 1280, 720, 24, 48000
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
LEAD, GAP, TAIL = 0.3, 0.22, 0.5            # 11-29：john 嫌死氣沉沉 → 句間收緊（原 0.5／0.35／0.7）
SLOW_MAX = 1.3                               # 動態比鏡頭短：最多放慢到 1.3 倍，再不夠才停在最後一格
NO = {"mt01": 1, "mt02": 2, "mt03": 3, "mt04": 4}


def font(size):
    # NotoSansCJK-Bold.ttc 的順序：JP, KR, SC, TC, HK → TC 是 index 3
    return ImageFont.truetype(FONT, size, index=3)


def load_wav(p):
    y, sr = sf.read(p, dtype="float32", always_2d=True)
    y = y.mean(1)
    if sr != SR:
        g = np.gcd(sr, SR)
        y = resample_poly(y, SR // g, sr // g).astype(np.float32)
    pk = np.abs(y).max() or 1.0
    return y * min(1.0, 0.89 / pk)                      # 每句峰值對齊（-1 dBFS 左右），初稿不做響度


def wrap(text, n=18):
    """每行 ≤n 字；優先在標點後斷。回傳「頁」列表，每頁最多兩行。"""
    lines, cur = [], ""
    for ch in text:
        cur += ch
        if len(cur) >= n or (len(cur) >= n - 5 and ch in "，。！？、；：…—」"):
            lines.append(cur.strip())
            cur = ""
    if cur.strip():
        lines.append(cur.strip())
    PUNCT = "，。！？、；：…—」）"
    for i in range(1, len(lines)):                  # 標點不放行首：搬回上一行行尾
        while lines[i] and lines[i][0] in PUNCT:
            lines[i - 1] += lines[i][0]
            lines[i] = lines[i][1:]
    lines = [x for x in lines if x]
    return [lines[i:i + 2] for i in range(0, len(lines), 2)]


def sub_layer(page):
    """字幕頁 → RGBA 1280×720（下方置中、白字黑框）。"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ft = font(38)
    y = H - 60 - 52 * len(page)
    for ln in page:
        d.text((W / 2, y), ln, font=ft, fill=(255, 255, 255, 255), anchor="mt", stroke_width=4, stroke_fill=(0, 0, 0, 230))
        y += 52
    return im


def title_layer(ep_no, name):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 170], fill=(0, 0, 0, 120))
    d.text((60, 40), f"《巷口的回聲》小劇場 {ep_no}", font=font(30), fill=(255, 225, 150, 255))
    d.text((60, 82), name, font=font(56), fill=(255, 255, 255, 255))
    return im


def clip_segments(m, k):
    """sNN.mp4＋延長段 sNN_b.mp4、sNN_c.mp4…（延長段從上一段最後一格接著拍）。"""
    base = f"{A}/clips/{m}/s{k:02d}"
    segs = [f"{base}.mp4"] if os.path.exists(f"{base}.mp4") else []
    for x in "bcdef":
        if segs and os.path.exists(f"{base}_{x}.mp4"):
            segs.append(f"{base}_{x}.mp4")
        else:
            break
    return segs


def clip_frames(paths):
    fr, fps = [], 16
    for n, p in enumerate(paths if isinstance(paths, list) else [paths]):
        cap = cv2.VideoCapture(p)
        fps = cap.get(cv2.CAP_PROP_FPS) or 16
        seg = []
        while True:
            ok, x = cap.read()
            if not ok:
                break
            seg.append(cv2.cvtColor(cv2.resize(x, (W, H)), cv2.COLOR_BGR2RGB))
        fr += seg[1:] if n else seg                     # 延長段第一格＝上一段最後一格，去掉重複
    return fr, fps


def build(m):
    sc = json.load(open(f"{EP}/{m}.json", encoding="utf-8"))
    vj = json.load(open(f"{EP}/{m}.voice.json", encoding="utf-8"))
    adj = {a["鏡"]: a["秒"] for a in vj.get("鏡頭秒數調整", [])}
    jobs = [j for j in json.load(open(f"{VO}/jobs.json", encoding="utf-8"))["jobs"] if j["ep"] == m]
    miss = [j["id"] for j in jobs if not os.path.exists(f"{VO}/{j['id']}.wav")]
    if miss:
        print(m, "還缺配音：", miss)
        return None
    t0, timeline, audio, subs = 0.0, [], [], []
    for s in sc["鏡頭"]:
        k = s["鏡"]
        base = adj.get(k, s["秒"])
        lines = [j for j in jobs if j["shot"] == k]
        t, items = LEAD, []
        for j in lines:
            y = load_wav(f"{VO}/{j['id']}.wav")
            items.append((t, y, j))
            t += len(y) / SR + GAP
        need = (t - GAP + TAIL) if lines else 0
        dur = max(base, need)
        for st, y, j in items:
            audio.append((t0 + st, y))
            pages = wrap(j["sub"])
            L = len(y) / SR
            tot = sum(sum(len(x) for x in p) for p in pages) or 1
            a = t0 + st
            for p in pages:                              # 每頁顯示時間照字數比例分
                b = a + L * sum(len(x) for x in p) / tot
                subs.append((a, b + (0.25 if p is pages[-1] else 0), p))
                a = b
        segs = clip_segments(m, k)
        timeline.append({"鏡": k, "開始": round(t0, 2), "秒": round(dur, 2), "原本秒數": base, "畫面": f"動態×{len(segs)}" if segs else "劇照",
                         "台詞": [{"id": j["id"], "角色": j["role"], "開始": round(t0 + st, 2), "長度": round(len(y) / SR, 2)} for st, y, j in items]})
        t0 += dur
    total = t0
    mix = np.zeros(int(total * SR) + SR, np.float32)
    for st, y in audio:
        i = int(st * SR)
        mix[i:i + len(y)] += y
    mix = np.clip(mix, -1, 1)
    os.makedirs(OUT, exist_ok=True)
    wav = f"{OUT}/{m}_vo.wav"
    sf.write(wav, np.stack([mix, mix], 1), SR)
    # 影像：逐格畫，用 pipe 給 ffmpeg
    mp4 = f"{OUT}/{m}_畫面配音.mp4"
    p = subprocess.Popen([FF, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4],
                         stdin=subprocess.PIPE)
    title = title_layer(NO[m], sc["片名"])
    sub_cache = {}
    for sh in timeline:
        k = sh["鏡"]
        segs = clip_segments(m, k)
        if segs:
            fr, cfps = clip_frames(segs)
            if len(fr) / cfps < sh["秒"]:                # 動態比鏡頭短 → 放慢（最多 SLOW_MAX 倍）
                cfps = max(cfps / SLOW_MAX, len(fr) / sh["秒"])
            still = None
            last_img = None
        else:
            fr, still = None, Image.open(f"{A}/picks/{m}/s{k:02d}.png").convert("RGB").resize((W, H), Image.LANCZOS)
        n = int(round(sh["秒"] * FPS))
        for i in range(n):
            t = sh["開始"] + i / FPS
            if fr is not None:
                idx = int(i / FPS * cfps)
                if idx < len(fr):
                    img = Image.fromarray(fr[idx])
                else:                                    # 11-30：動態放完 → 不硬停格，最後一格極慢推近（最多 1.05 倍）
                    if last_img is None:
                        last_img = Image.fromarray(fr[-1])
                    t_end = len(fr) / cfps
                    u = min(1.0, (i / FPS - t_end) / max(0.5, sh["秒"] - t_end))
                    z = 1.0 + 0.05 * u * u * (3 - 2 * u)
                    cw, ch = W / z, H / z
                    img = last_img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
            else:
                z = 1.0 + 0.04 * i / max(1, n - 1)
                cw, ch = W / z, H / z
                img = still.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
            img = img.convert("RGBA")
            if t < 3.0:                                  # 片名：第一格起 3 秒
                img.alpha_composite(title)
            for a, b, pg in subs:
                if a <= t < b:
                    key = "\n".join(pg)
                    if key not in sub_cache:
                        sub_cache[key] = sub_layer(pg)
                    img.alpha_composite(sub_cache[key])
            p.stdin.write(img.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    json.dump({"片名": sc["片名"], "總長秒": round(total, 1), "鏡頭": timeline}, open(f"{OUT}/{m}_timeline.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(m, sc["片名"], f"{total:.1f} 秒 →", mp4, flush=True)
    return mp4


if __name__ == "__main__":
    for m in (sys.argv[1:] or ["mt01", "mt02", "mt03", "mt04"]):
        build(m)
