"""12-01 版（從 animatic_1129 複製）：john「長鏡頭過多，短劇不太需要長鏡頭」→ 長鏡頭拆成 2～4 刀（全景／說話的人近景／聽的人近景輪流，臉跟著走、最多放大 1.6 倍），每個畫面 1.6～3.6 秒。
11-29 版：配音資料夾可換（VO）、台詞間隔收緊、長鏡頭多段動態接起來、動態比鏡頭短時先放慢到 1.3 倍再停最後一格、片頭不寫「初稿」。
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


# ── 12-01 快剪：長鏡頭拆刀（同一段動態連續播，換景別）
CUT_MAX, CUT_MIN, SINGLE_MAX = 3.6, 1.6, 4.5
FACES_JSON = json.load(open(f"{A}/edits/mgr_k3a_1129/faces.json"))
MGR = {"mt01_s04": 0, "mt01_s05": 0, "mt01_s06": 0, "mt01_s08": 0, "mt01_s11": 0, "mt02_s06": 0, "mt02_s07": 0, "mt02_s08": 1,
       "mt03_s02": 1, "mt03_s04": 0, "mt03_s05": 0, "mt03_s06": 1, "mt03_s07": 1, "mt03_s08": 1,
       "mt04_s01": 0, "mt04_s03": 0, "mt04_s05": 0, "mt04_s07": 0, "mt04_s09": 0}       # 店長是第幾張臉（同 mgr_k3a_swap_1129）
_YN = cv2.FaceDetectorYN.create("/home/john/studio/series/drama01/tools/models/face_detection_yunet_2023mar.onnx", "", (W, H), 0.6, 0.3, 50)


def detect(rgb):
    _YN.setInputSize((rgb.shape[1], rgb.shape[0]))
    _, out = _YN.detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    return [] if out is None else [tuple(map(float, f[:4])) for f in out if f[2] * f[3] > 24 * 24]


def ref_faces(m, k, first_rgb):
    key = f"{m}_s{k:02d}"
    if key in FACES_JSON:
        return [tuple(b[:4]) for b in FACES_JSON[key]["faces"]], MGR.get(key)
    return detect(first_rgb), None


def track(fr, refs, every=3, win=9):
    """每 every 格偵測一次，照上一格位置配對（最近的中心），沒偵測到就沿用；再做移動平均。回 [格][臉] → (x, y, w, h)。"""
    n = len(fr)
    cur = [list(r) for r in refs]
    raw = np.zeros((n, len(refs), 4), np.float32)
    for i in range(n):
        if i % every == 0 and refs:
            dets = detect(fr[i])
            used = set()
            for j, c in enumerate(cur):
                cx, cy = c[0] + c[2] / 2, c[1] + c[3] / 2
                best, bd = None, 0.8 * max(c[2], c[3])
                for q, d in enumerate(dets):
                    if q in used:
                        continue
                    dd = ((d[0] + d[2] / 2 - cx) ** 2 + (d[1] + d[3] / 2 - cy) ** 2) ** 0.5
                    if dd < bd:
                        best, bd = q, dd
                if best is not None:
                    used.add(best)
                    cur[j] = list(dets[best])
        raw[i] = cur if refs else raw[i]
    if n and refs:
        k = np.ones(win) / win
        for j in range(len(refs)):
            for c in range(4):
                v = np.pad(raw[:, j, c], (win // 2, win // 2), mode="edge")
                raw[:, j, c] = np.convolve(v, k, mode="valid")[:n]
    return raw


def plan_cuts(sh, nf, mgr_idx, sizes):
    """回 [(相對開始, 相對結束, 景別)]；景別 None＝原畫面，("face", j)＝第 j 張臉近景，("mid",)＝中間中景。"""
    D, t0 = sh["秒"], sh["開始"]
    if D <= SINGLE_MAX:
        return [(0.0, D, None)]
    pts = [0.0]
    for l in sh["台詞"]:
        r = l["開始"] - t0
        if r - pts[-1] >= CUT_MIN and D - r >= CUT_MIN:
            pts.append(r)
    pts.append(D)
    cuts = []
    for a, b in zip(pts, pts[1:]):
        k = max(1, int(np.ceil((b - a) / CUT_MAX)))
        cuts += [(a + (b - a) * i / k, a + (b - a) * (i + 1) / k) for i in range(k)]
    out, prev = [], None
    for j, (a, b) in enumerate(cuts):
        mid = t0 + (a + b) / 2
        spk = next((l["id"].split("_")[-1] for l in sh["台詞"] if l["開始"] <= mid < l["開始"] + l["長度"]), None)
        sf = None
        if nf:
            if spk == "mgr" and mgr_idx is not None:
                sf = mgr_idx
            elif spk and spk != "mgr":
                others = [q for q in range(nf) if q != mgr_idx]
                sf = max(others, key=lambda q: sizes[q]) if others else None
        lf = None
        if nf > 1:
            others = [q for q in range(nf) if q != sf]
            lf = max(others, key=lambda q: sizes[q]) if others else None
        if j == 0:
            f = None
        elif sf is not None and prev != ("face", sf):
            f = ("face", sf)
        elif lf is not None and prev != ("face", lf):
            f = ("face", lf)
        elif nf == 0 and prev != ("mid",):
            f = ("mid",)
        else:
            f = None if prev is not None else (("face", 0) if nf else ("mid",))
        out.append((a, b, f))
        prev = f
    return out


def frame_crop(img, box_now, framing):
    """img＝PIL 1280×720；box_now＝這一格每張臉 (x,y,w,h)（已換算到 img 座標）。"""
    if framing is None:
        return img
    if framing[0] == "mid":
        z, cx, cy = 1.4, W / 2, H / 2
    else:
        x, y, w, h = box_now[framing[1]]
        z = float(np.clip(0.30 * H / max(h, 1), 1.45, 1.6)) if h >= 40 else 1.4   # 12-01：1.3 倍跟全景太像、看起來像跳格
        cw, ch = W / z, H / z
        cx, cy = x + w / 2, y + h / 2 + 0.12 * ch
    cw, ch = W / z, H / z
    x0 = float(np.clip(cx - cw / 2, 0, W - cw))
    y0 = float(np.clip(cy - ch / 2, 0, H - ch))
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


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
            refs, mgr_idx = ref_faces(m, k, fr[0])
            tr = track(fr, refs)
            cuts = plan_cuts(sh, len(refs), mgr_idx, [r[3] for r in refs])
            sh["剪接"] = [[round(a_, 2), round(b_, 2), "全景" if f_ is None else ("中景" if f_[0] == "mid" else f"近景臉{f_[1]}")] for a_, b_, f_ in cuts]
        else:
            sh["剪接"] = [[0.0, sh["秒"], "劇照"]]
            fr, still = None, Image.open(f"{A}/picks/{m}/s{k:02d}.png").convert("RGB").resize((W, H), Image.LANCZOS)
        n = int(round(sh["秒"] * FPS))
        for i in range(n):
            t = sh["開始"] + i / FPS
            if fr is not None:
                idx = int(i / FPS * cfps)
                if idx < len(fr):
                    img = Image.fromarray(fr[idx])
                    zt = 1.0
                else:                                    # 11-30：動態放完 → 不硬停格，最後一格極慢推近（最多 1.05 倍）
                    if last_img is None:
                        last_img = Image.fromarray(fr[-1])
                    t_end = len(fr) / cfps
                    u = min(1.0, (i / FPS - t_end) / max(0.5, sh["秒"] - t_end))
                    z = 1.0 + 0.05 * u * u * (3 - 2 * u)
                    cw, ch = W / z, H / z
                    img = last_img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
                    zt = z
                rel = i / FPS
                fr_now = next((f_ for a_, b_, f_ in cuts if a_ <= rel < b_), None)
                if fr_now is not None:
                    bx = tr[min(idx, len(fr) - 1)] if len(refs) else []
                    bx = [((x_ - (W - W / zt) / 2) * zt, (y_ - (H - H / zt) / 2) * zt, w_ * zt, h_ * zt) for x_, y_, w_, h_ in bx]
                    img = frame_crop(img, bx, fr_now)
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
